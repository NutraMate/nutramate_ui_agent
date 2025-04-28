"""Sign in page."""

import solara

from nutramate_ui_agent import components
from nutramate_ui_agent.api.auth import Token
from nutramate_ui_agent.utils.alert import alert


@components.page(is_login_required=False)
def Page() -> None:
    """Sign in page component."""
    router = solara.use_router()
    solara.Text("Sign In")

    def login() -> None:
        Token().login(username="admin", password="pass")  # noqa: S106
        alert.success("Logged in as 'admin'")
        router.push("/")

    solara.Button("Login", on_click=login)
