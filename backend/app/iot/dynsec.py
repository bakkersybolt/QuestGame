"""Accounts and rights on the broker through Mosquitto's dynamic security ($CONTROL/dynamic-security/v1).

Each device gets its own account (username = client id = device_id) and its own role: it may publish
only on its own topics and read only its own cmd topic. The backend's admin account gets the role
`backend` on top of the admin role (which may read everything) so it can send commands.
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
    """The role that may send commands; "already exists" errors are fine (safe to repeat)."""
    return [
        {"command": "createRole", "rolename": BACKEND_ROLE},
        _acl(BACKEND_ROLE, "publishClientSend", contract.topic("+", contract.KIND_CMD)),
    ]


def add_backend_role(admin_user: str) -> Commands:
    """Note: the broker disconnects the admin client right after this, to apply its new rights."""
    return [{"command": "addClientRole", "username": admin_user, "rolename": BACKEND_ROLE}]


def create_device(device_id: str, password: str) -> Commands:
    role = device_role(device_id)
    acls = [
        _acl(role, "publishClientSend", contract.topic(device_id, kind)) for kind in contract.DEVICE_KINDS
    ]
    acls.append(_acl(role, "subscribeLiteral", contract.topic(device_id, contract.KIND_CMD)))
    return [
        {"command": "createRole", "rolename": role},
        *acls,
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
