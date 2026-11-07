"""Snapshot API answers of a running test backend and compare them with the frontend fixtures.

Reads a scenario (JSON, e.g. tools/snapshots/compass.json): `setup` steps that create what the requests
need, the `requests` to snapshot and `teardown` steps that clean up. A setup or teardown step with `run`
(a list of arguments, run from the project root) starts a program instead of a request, e.g. the simulator
with a scenario; `{base_url}` is the API address. In setup it must exit with 0 within `timeout` seconds
(default 120). Writes status and JSON body per request to --out, and with --compare checks per request with
a `fixture` the keys and value types against that export of a fixture file (frontend/src/test/fixtures/*.ts,
loaded with vite-node, or a JSON object).

    backend/.venv/bin/python tools/api_snapshot.py tools/snapshots/compass.json \\
        --base-url http://localhost:8204/api/v1 --compare frontend/src/test/fixtures/compass.ts

Exit code 0 when every status is as expected and every compared fixture matches; otherwise 1.
The admin password comes from APP_PASSWORD (environment, backend/.env, root .env) and is never printed;
secrets in answers (password, token, secret) are written as "***".
"""

import argparse
import asyncio
import json
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

from devtools import ROOT, app_password

DEFAULT_BASE_URL = "http://localhost:8201/api/v1"
ROLES = ("admin", "player", "anon")
SECRET_KEYS = re.compile(r"password|secret|token", re.IGNORECASE)
VAR = re.compile(r"\{(\w+)\}")
RUN_TIMEOUT_S = 120
DUMP_FIXTURES = ROOT / "tools" / "snapshots" / "dump_fixtures.ts"
VITE_NODE = ROOT / "frontend" / "node_modules" / ".bin" / "vite-node"

ClientFactory = Callable[[str], httpx.AsyncClient]


class SnapshotError(Exception):
    """A problem that stops the run (bad scenario, failed setup step, wrong password)."""


# --- scenario ------------------------------------------------------------------------------------------


def substitute(value: Any, variables: dict[str, Any]) -> Any:
    """Fills `{name}` in strings, lists and dicts. A string that is only `{name}` keeps the type of the
    variable (so `"{place_id}"` becomes the number)."""
    if isinstance(value, str):
        whole = VAR.fullmatch(value)
        if whole:
            return _lookup(whole.group(1), variables)
        return VAR.sub(lambda m: str(_lookup(m.group(1), variables)), value)
    if isinstance(value, list):
        return [substitute(item, variables) for item in value]
    if isinstance(value, dict):
        return {key: substitute(item, variables) for key, item in value.items()}
    return value


def _lookup(name: str, variables: dict[str, Any]) -> Any:
    if name not in variables:
        raise SnapshotError(f"onbekende variabele {{{name}}} (zet hem in 'vars', met 'save' of met --var)")
    return variables[name]


def load_scenario(path: Path) -> dict[str, Any]:
    scenario = json.loads(path.read_text(encoding="utf-8"))
    for section in ("setup", "requests", "teardown"):
        for step in scenario.get(section, []):
            if "run" in step:
                if section == "requests" or "name" not in step or not isinstance(step["run"], list):
                    name = step.get("name", "?")
                    raise SnapshotError(f"{section}: stap {name}: 'run' alleen in setup/teardown, als lijst")
                continue
            missing = {"name", "method", "path"} - step.keys()
            if missing:
                raise SnapshotError(
                    f"{section}: stap {step.get('name', '?')} mist {', '.join(sorted(missing))}"
                )
            if step.get("role", "admin") not in ROLES:
                raise SnapshotError(f"{section}: {step['name']}: rol moet een van {', '.join(ROLES)} zijn")
    return scenario


def redact(value: Any) -> Any:
    """Secrets (keys with password, secret or token) become "***"."""
    if isinstance(value, dict):
        return {
            key: "***" if SECRET_KEYS.search(key) and item is not None else redact(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def _dig(body: Any, dotted: str) -> Any:
    for part in dotted.split("."):
        if isinstance(body, list) and part.isdigit():
            body = body[int(part)]
        elif isinstance(body, dict) and part in body:
            body = body[part]
        else:
            raise SnapshotError(f"'{dotted}' staat niet in het antwoord")
    return body


# --- running -------------------------------------------------------------------------------------------


@dataclass
class Result:
    name: str
    method: str
    path: str
    role: str
    status: int
    body: Any
    expected: list[int] | None
    request_body: Any = None
    fixture: str | None = None

    @property
    def status_ok(self) -> bool:
        return self.status in self.expected if self.expected is not None else self.status < 500


@dataclass
class Session:
    clients: dict[str, httpx.AsyncClient]
    variables: dict[str, Any] = field(default_factory=dict)

    async def call(self, step: dict[str, Any]) -> Result:
        role = step.get("role", "admin")
        method = step["method"].upper()
        path = substitute(step["path"], self.variables).lstrip("/")
        body = substitute(step["body"], self.variables) if "body" in step else None
        kwargs: dict[str, Any] = {"json": body} if body is not None else {}
        response = await self.clients[role].request(method, path, **kwargs)
        try:
            data: Any = response.json() if response.content else None
        except ValueError:
            data = response.text
        expected = step.get("expect")
        if isinstance(expected, int):
            expected = [expected]
        result = Result(step["name"], method, path, role, response.status_code, data, expected, body)
        result.fixture = step.get("fixture")
        if result.status_ok:
            for name, dotted in step.get("save", {}).items():
                self.variables[name] = _dig(data, dotted)
        return result

    async def run(self, step: dict[str, Any]) -> int:
        """Runs the program of a `run` step from the project root; returns its exit code (124 = too slow)."""
        command = [str(part) for part in substitute(step["run"], self.variables)]
        process = await asyncio.create_subprocess_exec(
            *command, cwd=ROOT, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT
        )
        try:
            await asyncio.wait_for(process.communicate(), timeout=step.get("timeout", RUN_TIMEOUT_S))
        except TimeoutError:
            process.kill()
            await process.wait()
            return 124
        return process.returncode or 0


async def login_admin(client: httpx.AsyncClient, password: str) -> None:
    """POST /auth/login; without a password (login off, DEBUG on) nothing is needed."""
    if not password:
        return
    response = await client.post("auth/login", json={"password": password})
    if response.status_code == 401:
        raise SnapshotError("inloggen als beheerder mislukt: APP_PASSWORD klopt niet voor deze backend")
    if response.status_code != 204:
        raise SnapshotError(f"inloggen als beheerder gaf {response.status_code}")


def _setup_hint(result: Result) -> str:
    if result.status == 503:
        return (
            " - de backend bereikt de broker niet. Start hem (`docker compose up -d mosquitto`) en de "
            "backend met MQTT_ENABLED=true, of maak het apparaat zelf aan en draai met --no-setup "
            "--var device=<id> --var place_id=<id>"
        )
    return ""


async def run_scenario(
    scenario: dict[str, Any],
    base_url: str,
    password: str,
    *,
    variables: dict[str, Any] | None = None,
    setup: bool = True,
    teardown: bool = True,
    client_factory: ClientFactory | None = None,
    log: Callable[[str], None] = print,
) -> list[Result]:
    """Runs setup, requests and teardown; returns the results of the requests."""
    base = base_url.rstrip("/") + "/"
    factory = client_factory or (lambda url: httpx.AsyncClient(base_url=url, timeout=15))
    clients = {role: factory(base) for role in ROLES}
    known = {"base_url": base.rstrip("/"), **scenario.get("vars", {}), **(variables or {})}
    session = Session(clients, known)
    results: list[Result] = []
    try:
        await login_admin(clients["admin"], password)
        if setup:
            for step in scenario.get("setup", []):
                if "run" in step:
                    code = await session.run(step)
                    log(f"  setup {step['name']}: exit {code}")
                    if code != 0:
                        raise SnapshotError(f"setup-stap '{step['name']}' stopte met exitcode {code}")
                    continue
                result = await session.call(step)
                log(f"  setup {result.name}: {result.status}")
                if not result.status_ok:
                    raise SnapshotError(
                        f"setup-stap '{result.name}' gaf {result.status} "
                        f"(verwacht {result.expected or '< 500'}){_setup_hint(result)}"
                    )
        try:
            for step in scenario.get("requests", []):
                result = await session.call(step)
                results.append(result)
                mark = "ok " if result.status_ok else "FOUT"
                where = f"{result.method} {result.path} [{result.role}]"
                log(f"  {mark} {where} → {result.status}  ({result.name})")
        finally:
            if teardown:
                for step in scenario.get("teardown", []):
                    if "run" in step:
                        log(f"  teardown {step['name']}: exit {await session.run(step)}")
                        continue
                    try:
                        result = await session.call(step)
                        log(f"  teardown {result.name}: {result.status}")
                    except (SnapshotError, httpx.HTTPError) as error:
                        log(f"  teardown {step['name']} mislukt: {error}")
    finally:
        for client in clients.values():
            await client.aclose()
    return results


def write_results(results: list[Result], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    summary = []
    for index, result in enumerate(results, start=1):
        record = {
            "name": result.name,
            "request": {
                "method": result.method,
                "path": result.path,
                "role": result.role,
                "body": redact(result.request_body),
            },
            "status": result.status,
            "body": redact(result.body),
        }
        (out / f"{index:02d}-{result.name}.json").write_text(
            json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        summary.append({"name": result.name, "status": result.status, "status_ok": result.status_ok})
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


# --- comparing -----------------------------------------------------------------------------------------


def _kind(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int | float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    return "object"


def compare_shape(fixture: Any, actual: Any, path: str = "$") -> list[str]:
    """Differences in keys and value types (not in values). `null` on either side matches anything, an
    array is compared through its first element when both have one."""
    fixture_kind, actual_kind = _kind(fixture), _kind(actual)
    if "null" in (fixture_kind, actual_kind):
        return []
    if fixture_kind != actual_kind:
        return [f"{path}: fixture {fixture_kind}, backend {actual_kind}"]
    if fixture_kind == "object":
        diffs = [f"{path}.{key}: alleen in de fixture" for key in fixture if key not in actual]
        diffs += [f"{path}.{key}: alleen in de backend" for key in actual if key not in fixture]
        for key in fixture.keys() & actual.keys():
            diffs += compare_shape(fixture[key], actual[key], f"{path}.{key}")
        return sorted(diffs)
    if fixture_kind == "array" and fixture and actual:
        return compare_shape(fixture[0], actual[0], f"{path}[0]")
    return []


def compare_result(fixture: Any, result: Result) -> list[str]:
    """An error fixture (`{status, detail}`) is checked on status and detail, anything else on its shape."""
    if isinstance(fixture, dict) and set(fixture) == {"status", "detail"}:
        diffs = []
        if fixture["status"] != result.status:
            diffs.append(f"status: fixture {fixture['status']}, backend {result.status}")
        detail = result.body.get("detail") if isinstance(result.body, dict) else None
        if fixture["detail"] != detail:
            diffs.append(f"detail: fixture {fixture['detail']!r}, backend {detail!r}")
        return diffs
    return compare_shape(fixture, result.body)


def load_fixtures(path: Path) -> dict[str, Any]:
    """The exports of a fixture file: .ts through vite-node (functions left out), else a JSON object."""
    if path.suffix != ".ts":
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise SnapshotError(f"{path}: verwacht een JSON-object (naam → waarde)")
        return data
    if not VITE_NODE.exists():
        raise SnapshotError("frontend/node_modules ontbreekt (npm install of een symlink in een worktree)")
    completed = subprocess.run(
        [str(VITE_NODE), "--root", "frontend", str(DUMP_FIXTURES), "--", str(path.resolve())],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise SnapshotError(f"{path} laden mislukt:\n{completed.stderr.strip()}")
    return json.loads(completed.stdout)


def compare_all(results: list[Result], fixtures: dict[str, Any], log: Callable[[str], None] = print) -> bool:
    """Prints the differences per request with a fixture; True when all compared fixtures match and at least
    one was compared."""
    compared, ok = 0, True
    for result in results:
        if not result.fixture:
            continue
        if result.fixture not in fixtures:
            log(f"  overgeslagen {result.name}: fixture {result.fixture} niet in de vergeleken bestanden")
            continue
        compared += 1
        diffs = compare_result(fixtures[result.fixture], result)
        if diffs:
            ok = False
            log(f"  VERSCHIL {result.name} ↔ {result.fixture}:")
            for diff in diffs:
                log(f"    {diff}")
        else:
            log(f"  klopt {result.name} ↔ {result.fixture}")
    if compared == 0:
        log("  geen enkele fixture vergeleken: noemt het scenario 'fixture' bij de verzoeken?")
        return False
    return ok


# --- command line --------------------------------------------------------------------------------------


def _parse_var(text: str) -> tuple[str, Any]:
    key, sep, value = text.partition("=")
    if not sep or not key:
        raise argparse.ArgumentTypeError("gebruik --var naam=waarde")
    return key, int(value) if value.lstrip("-").isdigit() else value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="API-antwoorden vastleggen en vergelijken met de fixtures.")
    parser.add_argument(
        "scenario", type=Path, help="scenariobestand (JSON), bijv. tools/snapshots/compass.json"
    )
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help=f"standaard {DEFAULT_BASE_URL}")
    parser.add_argument("--out", type=Path, help="uitvoermap (standaard een nieuwe tijdelijke map)")
    parser.add_argument(
        "--compare", type=Path, action="append", default=[], help="fixturebestand (.ts of .json)"
    )
    parser.add_argument("--var", type=_parse_var, action="append", default=[], help="naam=waarde")
    parser.add_argument("--no-setup", action="store_true", help="setup overslaan (alles bestaat al)")
    parser.add_argument("--no-teardown", action="store_true", help="niets opruimen na afloop")
    args = parser.parse_args(argv)

    try:
        scenario = load_scenario(args.scenario)
        print(f"Scenario {args.scenario} tegen {args.base_url}")
        results = asyncio.run(
            run_scenario(
                scenario,
                args.base_url,
                app_password(),
                variables=dict(args.var),
                setup=not args.no_setup,
                teardown=not args.no_teardown,
            )
        )
        out = args.out or Path(tempfile.mkdtemp(prefix="api-snapshot-"))
        write_results(results, out)
        print(f"Antwoorden in {out}")
        ok = all(result.status_ok for result in results)
        if args.compare:
            fixtures: dict[str, Any] = {}
            for path in args.compare:
                fixtures.update(load_fixtures(path))
            print("Vergelijken met de fixtures:")
            ok = compare_all(results, fixtures) and ok
    except SnapshotError as error:
        print(f"Gestopt: {error}", file=sys.stderr)
        return 1
    except httpx.HTTPError as error:
        print(f"Backend niet bereikbaar op {args.base_url}: {error}", file=sys.stderr)
        return 1
    print("Alles klopt." if ok else "Er zijn verschillen of onverwachte statussen.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
