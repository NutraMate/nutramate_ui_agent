"""Sign in page."""

import solara

from nutramate_ui_agent import components


@components.page
def Page() -> None:
    """Sign in page component."""
    solara.Text("Sign In")
