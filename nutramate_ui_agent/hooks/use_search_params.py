"""use_search_params hook."""

import solara

__all__ = ["use_search_params"]


def use_search_params() -> dict[str, str]:
    """Parse the search parameter from the current URL and returns it as a dictionary.

    If the URL does not contain a search parameter or if the search parameter is empty,
    an empty dictionary is returned.

    :return: A dictionary of key-value pairs from the search parameter.
    """
    router = solara.use_router()
    search = router.search

    if search is None or search.strip() == "":
        return {}

    params: dict[str, str] = {}
    for param in search.split("&"):
        key, value = param.split("=", 1)
        if value.strip() == "":
            continue

        params[key] = value

    return params
