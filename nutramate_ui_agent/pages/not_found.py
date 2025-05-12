"""Page to handle 404 errors."""

from http import HTTPStatus

from nutramate_ui_agent import components
from nutramate_ui_agent.utils.decorators import page


@page(is_login_required=False)
def Page() -> None:
    """Page to handle 404 errors."""
    components.Error(HTTPStatus.NOT_FOUND, "Oops! Something is missing :(")
