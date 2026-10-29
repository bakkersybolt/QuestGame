"""PlatformIO pre-script for [env:ota]: OTA host and password without `export`.

Reads OTA_HOST and OTA_PASSWORD from the .env in the project root; a shell variable with the same name wins.
`--upload-port <host>` on the command line (`appcreator flash --env ota --port <host>`) wins over OTA_HOST.

The host is required: the firmware cannot tell which device you mean (several can be provisioned), so set
OTA_HOST=<device_id>.local (or an IP address) in .env. Only an upload needs the values; a plain build works
without them. The password is passed to espota and never printed.
"""

import os
from pathlib import Path

Import("env")  # noqa: F821 - provided by PlatformIO (SCons)

UPLOAD_TARGETS = {"upload", "uploadfs", "uploadfsota"}


def read_dotenv(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and key and not key.startswith("#"):
                values[key.strip()] = value.strip().strip("'\"")
    return values


def setting(name: str, dotenv: dict[str, str]) -> str:
    return os.environ.get(name) or dotenv.get(name, "")


def fail(message: str) -> None:
    print(f"\nFout (env:ota): {message}\n")
    env.Exit(1)  # noqa: F821


def configure(uploading: bool) -> None:
    root = Path(env.subst("$PROJECT_DIR")).resolve().parent  # noqa: F821 - firmware/ -> project root
    dotenv = read_dotenv(root / ".env")

    host = env.subst("$UPLOAD_PORT") or setting("OTA_HOST", dotenv)  # noqa: F821
    if not uploading:
        # A plain build needs no host; a placeholder keeps the platform from printing a misleading error
        env.Replace(UPLOAD_PORT=host or "ota-host-not-set")  # noqa: F821
        return
    if not host:
        fail(
            "geen OTA_HOST. Zet OTA_HOST=<device_id>.local (of het IP-adres van de controller) in de .env "
            "in de projectroot, of geef --upload-port <device_id>.local."
        )
    password = setting("OTA_PASSWORD", dotenv)
    if not password:
        fail(
            "geen OTA_PASSWORD. Zet het in de .env in de projectroot (hetzelfde wachtwoord dat "
            "tools/provision_device.py op de controller zette)."
        )

    env.Replace(UPLOAD_PORT=host)  # noqa: F821
    env.Append(UPLOAD_FLAGS=[f"--auth={password}"])  # noqa: F821
    # The platform calls espota with --debug, which prints every option including the password
    env.AddPreAction("upload", drop_espota_debug)  # noqa: F821
    print(f"OTA-upload naar {host} (wachtwoord uit OTA_PASSWORD)")


def drop_espota_debug(source, target, env) -> None:  # noqa: ARG001 - SCons action signature
    env.Replace(UPLOADERFLAGS=[flag for flag in env["UPLOADERFLAGS"] if flag != "--debug"])


configure(bool(set(COMMAND_LINE_TARGETS) & UPLOAD_TARGETS))  # noqa: F821
