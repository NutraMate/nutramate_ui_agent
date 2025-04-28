"""Error page."""

from http import HTTPStatus

from nutramate_ui_agent import components


@components.page(is_login_required=False)
def Page() -> None:
    """Error page."""
    components.Error(HTTPStatus.INTERNAL_SERVER_ERROR, "Oops! Something went wrong :(")
