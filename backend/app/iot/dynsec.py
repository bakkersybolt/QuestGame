"""Accounts and rights on the broker through Mosquitto's dynamic security ($CONTROL/dynamic-security/v1).

Each device gets its own account (username = client id = device_id) and its own role: it may publish
only on its own topics and read only its own cmd, mode, compass and log_chunk_ack topics. The backend's admin
account gets the role `backend` on top of the admin role (which may read everything) so it can send commands,
publish the mode and the compass, and acknowledge log chunks.
"""

from typing import Any

from app.iot import contract

CONTROL_TOPIC = "$CONTROL/dynamic-security/v1"
RESPONSE_TOPIC = f"{CONTROL_TOPIC}/response"
BACKEND_ROLE = "backend"

Commands = list[dict[str, Any]]


def device_role(device_id: str) -> str:
    return f"device-{device_id}"


def _acl(rolename: str, acltype: str, topic: str) -> dict[str, Any]:
    return {"command": "addRoleACL", "rolename": rolename, "acltype": acltype, "topic": topic, "allow": True}


def get_client(username: str) -> Commands:
    return [{"command": "getClient", "username": username}]


def backend_role() -> Commands:
    """The role that may send commands, publish mode and compass and acknowledge log chunks; "already exists"
    is fine (repeatable).

    Also sent after every connect, so a role made before a new topic (e.g. `mode`) gets it too.
    """
    return [
        {"command": "createRole", "rolename": BACKEND_ROLE},
        _acl(BACKEND_ROLE, "publishClientSend", contract.topic("+", contract.KIND_CMD)),
        _acl(BACKEND_ROLE, "publishClientSend", contract.topic("+", contract.KIND_MODE)),
        _acl(BACKEND_ROLE, "publishClientSend", contract.topic("+", contract.KIND_COMPASS)),
        _acl(BACKEND_ROLE, "publishClientSend", contract.topic("+", contract.KIND_LOG_CHUNK_ACK)),
    ]


def add_backend_role(admin_user: str) -> Commands:
    """Note: the broker disconnects the admin client right after this, to apply its new rights."""
    return [{"command": "addClientRole", "username": admin_user, "rolename": BACKEND_ROLE}]


def device_acls(device_id: str) -> Commands:
    """The rights of a device: publish on its own topics (every kind in DEVICE_KINDS, also log_chunk), read
    its own cmd, mode, compass and log_chunk_ack.

    Also sent at startup for every existing device, so a role made before a new kind (e.g. `live`) gets it
    too. Send that with ignore_errors=True: "ACL with this topic already exists" means it was already right.
    """
    role = device_role(device_id)
    acls = [
        _acl(role, "publishClientSend", contract.topic(device_id, kind)) for kind in contract.DEVICE_KINDS
    ]
    acls.append(_acl(role, "subscribeLiteral", contract.topic(device_id, contract.KIND_CMD)))
    acls.append(_acl(role, "subscribeLiteral", contract.topic(device_id, contract.KIND_MODE)))
    acls.append(_acl(role, "subscribeLiteral", contract.topic(device_id, contract.KIND_COMPASS)))
    acls.append(_acl(role, "subscribeLiteral", contract.topic(device_id, contract.KIND_LOG_CHUNK_ACK)))
    return acls


def create_device(device_id: str, password: str) -> Commands:
    role = device_role(device_id)
    return [
        {"command": "createRole", "rolename": role},
        *device_acls(device_id),
        {
            "command": "createClient",
            "username": device_id,
            "clientid": device_id,
            "password": password,
            "roles": [{"rolename": role}],
        },
    ]


def delete_device(device_id: str) -> Commands:
    return [
        {"command": "deleteClient", "username": device_id},
        {"command": "deleteRole", "rolename": device_role(device_id)},
    ]


def set_password(device_id: str, password: str) -> Commands:
    return [
        {"command": "setClientPassword", "username": device_id, "password": password},
        # Drop the current connection, so the old password stops working right away
        {"command": "disableClient", "username": device_id},
        {"command": "enableClient", "username": device_id},
    ]
