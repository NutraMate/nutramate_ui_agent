"""Error page."""

from fastapi import status

from nutramate_ui_agent import components
from nutramate_ui_agent.hooks import use_search_params
from nutramate_ui_agent.utils.decorators import page


@page(is_login_required=False)
def Page() -> None:
    """Error page."""
    params = use_search_params()
    try:
        code = int(params.get("status", status.HTTP_500_INTERNAL_SERVER_ERROR))
    except ValueError:
        code = status.HTTP_500_INTERNAL_SERVER_ERROR

    message = params.get("message", "Oops! Something went wrong :(")

    components.Error(code, message)
