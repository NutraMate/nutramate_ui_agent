"""Page to initialize the system."""

import solara

from nutramate_ui_agent.components.outputs import ProgressOverlay
from nutramate_ui_agent.scripts.init import Init, is_initialized
from nutramate_ui_agent.utils.decorators import page


@page(is_login_required=False)
def Page() -> None:
    """Initialize the page without requiring login.

    This function sets up the initial state of the page using the Init class.
    """
    router = solara.use_router()

    Init()

    if is_initialized():
        router.push("/")
        return

    ProgressOverlay(message="Initializing the system...")
