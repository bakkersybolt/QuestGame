"""Live signals for the console: `notify_console(player_id)` tells the open /console/stream connections of
that player to fetch GET /console again (`{"type": "console"}`).

Stub from the sprint 5 foundation; track B fills it in. Callers (linking, reset, online/offline) may already
call it: until then it does nothing.
"""

CONSOLE_EVENT = {"type": "console"}


async def notify_console(player_id: int) -> None:
    """Sends `{"type": "console"}` to every open /console/stream connection of this player. Never raises."""
    return None
