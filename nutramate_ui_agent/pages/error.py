"""Error page."""

from http import HTTPStatus

import components
import solara


@solara.component
def Page() -> None:
    """Error page."""
    components.Error(HTTPStatus.INTERNAL_SERVER_ERROR, "Oops! Something went wrong :(")
