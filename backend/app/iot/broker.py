"""The backend's connection to the MQTT broker (aiomqtt), with automatic reconnect.

- Subscribes to the device topics of the contract and hands every message to `on_message`.
- Sends commands (devices/<id>/cmd) and dynamic security requests, and waits for their answers.
"""

import asyncio
import json
import logging
import ssl
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

import aiomqtt

from app.core.config import Settings
from app.iot import contract, dynsec

logger = logging.getLogger(__name__)

MessageHandler = Callable[[str, bytes], Awaitable[None]]
ConnectedHandler = Callable[[], Awaitable[None]]
SentHandler = Callable[[str, bytes], Awaitable[None]]

RECONNECT_MIN_S = 1.0
RECONNECT_MAX_S = 30.0
DYNSEC_TIMEOUT_S = 5.0

# Errors that mean "already as wanted": the bootstrap and cleanup are safe to repeat
IGNORABLE_ERRORS = ("already exists", "not found")


class BrokerUnavailable(RuntimeError):
    """The broker cannot be reached right now; the API answers 503."""


class DynsecError(RuntimeError):
    pass


class Broker:
    def __init__(
        self,
        settings: Settings,
        on_message: MessageHandler,
        on_connected: ConnectedHandler | None = None,
        on_sent: SentHandler | None = None,
    ) -> None:
        self._settings = settings
        self._on_message = on_message
        # Runs after every (re)connect, once subscribed; the reader already runs, so it may call dynsec()
        self._on_connected = on_connected
        # Runs after every publish on a device topic (devices/<id>/...), for the message journal
        self._on_sent = on_sent
        self._client: aiomqtt.Client | None = None
        self._connected = asyncio.Event()
        self._pending: dict[str, asyncio.Future[list[dict[str, Any]]]] = {}
        self._role_assigned = False

    @property
    def connected(self) -> bool:
        return self._connected.is_set()

    async def run(self) -> None:
        """Keeps the connection up until the task is cancelled."""
        delay = RECONNECT_MIN_S
        while True:
            try:
                async with self._new_client() as client:
                    delay = RECONNECT_MIN_S
                    await self._serve(client)
            except asyncio.CancelledError:
                raise
            except Exception as error:
                if self._role_assigned:
                    logger.info("Rol %s toegekend; opnieuw verbinden", dynsec.BACKEND_ROLE)
                    delay = 0
                elif self._connected.is_set():
                    logger.warning("MQTT-verbinding verbroken: %s", error)
                else:
                    logger.warning(
                        "MQTT-broker niet bereikbaar op %s:%s (%s); opnieuw over %.0f s",
                        self._settings.MQTT_HOST,
                        self._settings.MQTT_PORT,
                        error,
                        delay,
                    )
            finally:
                self._role_assigned = False
                self._client = None
                self._connected.clear()
                for future in self._pending.values():
                    if not future.done():
                        future.set_exception(BrokerUnavailable("verbinding met de broker verbroken"))
                self._pending.clear()
            await asyncio.sleep(delay)
            delay = min(max(delay, RECONNECT_MIN_S) * 2, RECONNECT_MAX_S)

    def _new_client(self) -> aiomqtt.Client:
        settings = self._settings
        return aiomqtt.Client(
            hostname=settings.MQTT_HOST,
            port=settings.MQTT_PORT,
            username=settings.MQTT_ADMIN_USER,
            password=settings.MQTT_ADMIN_PASSWORD,
            # Unique per process: a backend in a worktree must not push the main backend off the broker
            identifier=f"backend-{uuid.uuid4().hex[:8]}",
            tls_context=ssl.create_default_context() if settings.MQTT_TLS else None,
            keepalive=30,
        )

    async def _serve(self, client: aiomqtt.Client) -> None:
        self._client = client
        await client.subscribe(dynsec.RESPONSE_TOPIC, qos=1)
        reader = asyncio.create_task(self._read(client))
        try:
            self._connected.set()
            if await self._ensure_backend_role():
                # The broker drops this connection to apply the new role: wait for that and reconnect.
                # Until then the API answers 503 instead of publishing on a connection that is closing.
                self._connected.clear()
                await reader
            for kind, qos in contract.DEVICE_KINDS.items():
                await client.subscribe(contract.topic("+", kind), qos=qos)
            logger.info("Verbonden met MQTT-broker %s:%s", self._settings.MQTT_HOST, self._settings.MQTT_PORT)
            if self._on_connected is not None:
                # A failing hook never drops the connection: the messages keep coming in
                try:
                    await self._on_connected()
                except Exception:
                    logger.exception("Fout na het verbinden met de MQTT-broker")
            await reader
        finally:
            reader.cancel()

    async def _ensure_backend_role(self) -> bool:
        """Gives the admin account the backend role once; True when it was just assigned."""
        admin = self._settings.MQTT_ADMIN_USER
        response = await self.dynsec(dynsec.get_client(admin))
        roles = {role["rolename"] for role in response[0].get("data", {}).get("client", {}).get("roles", [])}
        if dynsec.BACKEND_ROLE in roles:
            return False
        await self.dynsec(dynsec.backend_role(), ignore_errors=True)
        self._role_assigned = True
        # No answer to wait for: the broker disconnects this client to apply the new role
        await self.publish(dynsec.CONTROL_TOPIC, {"commands": dynsec.add_backend_role(admin)}, qos=1)
        return True

    async def _read(self, client: aiomqtt.Client) -> None:
        async for message in client.messages:
            topic = message.topic.value
            raw = message.payload
            payload = bytes(raw) if isinstance(raw, bytes | bytearray) else str(raw).encode()
            if topic == dynsec.RESPONSE_TOPIC:
                self._resolve_dynsec(payload)
                continue
            try:
                await self._on_message(topic, payload)
            except Exception:
                logger.exception("Fout bij verwerken van bericht op %s", topic)

    async def publish(self, topic: str, payload: dict[str, Any], qos: int = 1, retain: bool = False) -> None:
        if self._client is None or not self.connected:
            raise BrokerUnavailable("MQTT-broker niet verbonden")
        message = json.dumps(payload, separators=(",", ":"))
        try:
            await self._client.publish(topic, message, qos=qos, retain=retain)
        except aiomqtt.MqttError as error:  # the connection dropped between the check and the publish
            raise BrokerUnavailable(f"MQTT-broker niet verbonden ({error})") from error
        if self._on_sent is not None and contract.parse_topic(topic) is not None:
            try:
                await self._on_sent(topic, message.encode())
            except Exception:
                logger.exception("Fout bij vastleggen van verzonden bericht op %s", topic)

    async def send_command(self, device_id: str, command: contract.Command) -> None:
        await self.publish(
            contract.topic(device_id, contract.KIND_CMD), command.model_dump(), qos=contract.CMD_QOS
        )

    async def dynsec(self, commands: dynsec.Commands, ignore_errors: bool = False) -> list[dict[str, Any]]:
        """Sends dynamic security commands and returns their responses; raises DynsecError on a real error."""
        request_id = uuid.uuid4().hex
        tagged = [{**command, "correlationData": f"{request_id}:{i}"} for i, command in enumerate(commands)]
        future: asyncio.Future[list[dict[str, Any]]] = asyncio.get_running_loop().create_future()
        self._pending[request_id] = future
        try:
            await self.publish(dynsec.CONTROL_TOPIC, {"commands": tagged}, qos=1)
            async with asyncio.timeout(DYNSEC_TIMEOUT_S):
                responses = await future
        except TimeoutError as error:
            raise BrokerUnavailable("geen antwoord van de dynamic security van de broker") from error
        finally:
            self._pending.pop(request_id, None)

        errors = [r for r in responses if r.get("error")]
        if ignore_errors:
            errors = [r for r in errors if not any(text in r["error"].lower() for text in IGNORABLE_ERRORS)]
        if errors:
            raise DynsecError("; ".join(f"{r.get('command')}: {r['error']}" for r in errors))
        return responses

    def _resolve_dynsec(self, payload: bytes) -> None:
        try:
            responses = json.loads(payload).get("responses", [])
        except (ValueError, AttributeError):
            return
        if not responses:
            return
        request_id = str(responses[0].get("correlationData", "")).split(":")[0]
        future = self._pending.get(request_id)
        if future and not future.done():
            future.set_result(responses)
