"""Page to handle 404 errors."""

from http import HTTPStatus

import components


@components.component
def Page() -> None:
    """Page to handle 404 errors."""
    components.Error(HTTPStatus.NOT_FOUND, "Oops! Something is missing :(")
