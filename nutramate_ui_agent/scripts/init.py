"""Script to initialize the system."""

# pyright: reportImportCycles=none

from collections.abc import Callable
from typing import cast

import solara

from nutramate_ui_agent.utils.decorators import component, handle_error

_is_initialized = solara.reactive(value=False)
_client_id = solara.reactive(value=cast("str | None", None))


def is_initialized() -> bool:
    """Check if the system is initialized.

    :return: True if the system is initialized
    """
    return _is_initialized.value


@solara.component_vue("init.vue")
def _Init(
    *,
    event_set_client_id: Callable[[str], None],
    event_on_error: Callable[[str], None]
) -> None:
    pass


@component
def Init() -> None:
    """Initialize the system.

    This function initializes the system by setting the client ID and
    marking the system as initialized. If the system is already initialized,
    it does nothing.
    """
    router = solara.use_router()

    if _is_initialized.value:
        return

    def set_client_id(client_id: str) -> None:
        _client_id.value = client_id
        _is_initialized.value = True

    @handle_error(router=router)
    def on_error(error: str) -> None:
        raise RuntimeError(error)

    _Init(event_set_client_id=set_client_id, event_on_error=on_error)


def get_client_id() -> str:
    """Get the current client id stored in the session storage.

    :return: The current client id
    """
    if _client_id.value is None:
        raise RuntimeError(f"No client id found for kernel '{solara.get_kernel_id()}'")

    return _client_id.value
