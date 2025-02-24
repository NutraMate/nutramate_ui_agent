"""Use alert hook."""

import time
from collections.abc import Callable
from datetime import timedelta
from typing import Literal, TypedDict

import solara
import solara.lab

DURATION: timedelta | None = None


class AlertState(TypedDict):
    """Alert state."""

    text: str
    type: Literal["success", "info", "warning", "error"]


alert_state: solara.Reactive[AlertState | None] = solara.reactive(None)


class Alert:
    """Alert."""

    def _set(self, a: AlertState) -> None:
        self.dismiss()
        alert_state.value = a

        if not a or not DURATION:
            return

        @solara.lab.task
        def task() -> None:
            time.sleep(DURATION.total_seconds())
            self.dismiss()

        task()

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

    def dismiss(self) -> None:
        """Immediately dismiss the alert."""
        alert_state.value = None


alert = Alert()


@solara.component_vue("alert.vue")
def _Alert(
    *, state: AlertState, duration: int | None, event_on_close: Callable[[], None]
) -> None:
    pass


@solara.component
def AlertProvider() -> None:
    """Alert provider."""
    _Alert(
        state=alert_state.value,
        duration=DURATION.total_seconds() * 1000 if DURATION else None,
        event_on_close=lambda _: alert.dismiss(),
    )


__all__ = ["AlertProvider", "alert"]
