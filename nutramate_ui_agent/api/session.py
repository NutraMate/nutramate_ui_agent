"""Session component."""

from collections.abc import Callable

import solara

from nutramate_ui_agent.components import component

__all__ = [
    "Session",
    "client_id",
]

client_id = solara.reactive("")


@solara.component_vue("session.vue")
def _Session(*, key: str, value: str, on_value: Callable[[str], None]) -> None:
    pass


@component
def Session(key: str, value: str, on_change: Callable[[str], None]) -> None:
    """Store a value in the session storage.

    :param key: The key to store the value at
    :param value: The value to store
    :param on_change: A callback to call when the value changes
    """
    _Session(key=key, value=value, on_value=on_change)


@component
def ClientIDProvider() -> None:
    _Session(key="client_id", value=client_id.value, on_value=client_id.set)
