"""Use alert hook."""

from collections.abc import Callable
from typing import Literal, TypedDict

import solara

from nutramate_ui_agent.utils.decorators import component, component_vue

__all__ = ["AlertProvider", "alert"]


class AlertState(TypedDict):
    """Alert state."""

    text: str
    type: Literal["success", "info", "warning", "error"]


alerts: solara.Reactive[list[AlertState]] = solara.reactive(
    [],
)


class Alert:
    """Alert."""

    def _set(self, a: AlertState) -> None:
        alerts.value = [*alerts.value, a]

    def info(self, text: str) -> None:
        """Show info alert.

        :param text: Text of the alert
        """
        self._set(AlertState(text=text, type="info"))

    def success(self, text: str) -> None:
        """Show success alert.

        :param text: Text of the alert
        """
        self._set(AlertState(text=text, type="success"))

    def warning(self, text: str) -> None:
        """Show warning alert.

        :param text: Text of the alert
        """
        self._set(AlertState(text=text, type="warning"))

    def error(self, text: str) -> None:
        """Show error alert.

        :param text: Text of the alert
        """
        self._set(AlertState(text=text, type="error"))

    def dismiss(self, index: int) -> None:
        """Dismiss the alert.

        :param index: Index of the alert to dismiss
        """
        alerts.value = [alert for i, alert in enumerate(alerts.value) if i != index]


alert = Alert()


@component_vue("alert.vue")
def _Alert(*, alerts: list[AlertState], event_on_close: Callable[[int], None]) -> None:
    pass


@component
def AlertProvider() -> None:
    """Alert provider."""
    _Alert(
        alerts=alerts.value,
        event_on_close=lambda index: alert.dismiss(index),
    )
