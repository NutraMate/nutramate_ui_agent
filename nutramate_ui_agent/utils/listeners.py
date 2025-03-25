"""Event listeners."""

from collections.abc import Callable, Iterable

__all__ = [
    "get_on_home_listeners",
    "on_home",
]


OnHomeListener = Callable[[], None]
_on_home_listeners: set[OnHomeListener] = set()


def get_on_home_listeners() -> Iterable[OnHomeListener]:
    """Get the list of functions to be called when navigating to the home page."""
    return _on_home_listeners


def on_home(func: OnHomeListener) -> OnHomeListener:
    """Register a function to be called when navigating to the home page."""
    _on_home_listeners.add(func)

    return func
