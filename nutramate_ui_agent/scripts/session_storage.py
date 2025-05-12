"""Session component."""

from collections.abc import Callable

import solara

from nutramate_ui_agent.utils.decorators import component

__all__ = [
    "Session",
]


@solara.component_vue("session_storage.vue")
def _Session(*, key: str, value: str, on_value: Callable[[str], None]) -> None:
    pass


@component
def Session(key: str, value: str, on_change: Callable[[str], None]) -> None:
    """Store a value in the session storage.

    :param key: The key to store the value at
    :param value: The initial value to store if there is no existing value
    :param on_change: A callback to call when the value changes
    """
    _Session(key=key, value=value, on_value=on_change)
