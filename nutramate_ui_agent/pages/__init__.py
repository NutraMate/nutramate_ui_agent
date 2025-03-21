"""Layout for the pages."""

import logging
import logging.config
import sys
from collections.abc import Callable
from pathlib import Path

__all__ = [
    "on_home",
]

# Add the root directory of the app
sys.path.insert(0, str(Path(__file__).parent.parent))

import solara
import solara.lab
import solara.server.starlette
from dotenv import load_dotenv
from reacton import ipyvuetify as rv

import components
import utils
from api import email_
from utils import alert
from utils.themes import Color

if not load_dotenv():
    raise RuntimeError("Failed to load environment variables")

logger = logging.getLogger(__name__)

OnHomeListener = Callable[..., None]
_on_home_listeners: set[OnHomeListener] = set()


def on_home(func: OnHomeListener) -> OnHomeListener:
    """Register a function to be called when navigating to the home page."""
    _on_home_listeners.add(func)

    return func


@components.component
def Header() -> None:
    """Header of the page."""
    dialog_opened = solara.use_reactive(value=False)

    is_button_disabled = solara.use_reactive(value=False)
    is_loading = solara.use_reactive(value=False)

    feedback = solara.use_reactive("")

    solara.use_effect(
        lambda: is_button_disabled.set(not feedback.value.strip()), [feedback.value]
    )

    with components.Head():
        solara.Title("NutraMate AI")
        solara.Meta(
            name="description",
            property="og:description",
            content="NutraMate AI Web Application",
        )

    with solara.Row(
        justify="space-between",
        gap="0",
        style={
            "align-items": "center",
        },
    ):
        solara.Text(
            "Empowering pharmacies with AI",
            style={
                "font-size": "1.2rem",
                "font-weight": "bold",
                "color": Color.primary,
                "width": "33%",
            },
        )

        with solara.Link(
            "/",
            style={
                "width": "20%",
                "display": "flex",
                "justify-content": "center",
            },
        ):
            image = components.Image(
                "public/images/logo.webp",
                style={
                    "width": "100%",
                    "height": "auto",
                },
            )

            def on_click() -> None:
                for func in _on_home_listeners:
                    func()

            rv.use_event(image, "click", lambda *_: on_click())

        with solara.Div(
            style={
                "width": "33%",
                "display": "flex",
                "justify-content": "flex-end",
            }
        ):
            solara.Button(
                "Feedback",
                outlined=True,
                color=Color.primary,
                on_click=lambda: dialog_opened.set(True),
            ).meta(ref="feedback_button")

    def send_feedback() -> None:
        is_loading.value = True
        is_button_disabled.value = True

        try:
            email_.send(feedback.value)
        except Exception:
            alert.error("Something went wrong. Please try again later.")
            logger.exception("")
        else:
            alert.success("Thank you for your feedback!")
        finally:
            is_loading.value = False
            is_button_disabled.value = False

    with solara.lab.ConfirmationDialog(
        dialog_opened,
        title="Share Feedback",
        ok=solara.Button(
            "Send",
            color=Color.primary,
            disabled=is_button_disabled.value,
            loading=is_loading.value,
            style={
                "color": "white",
            },
        ),
        cancel=solara.Button(
            "Cancel",
            disabled=is_loading.value,
        ),
        on_ok=send_feedback,
        on_close=lambda: feedback.set(""),
        persistent=is_loading.value,
    ):
        solara.InputTextArea(
            "Your message",
            value=feedback.value,
            on_value=feedback.set,
            disabled=is_loading.value,
            continuous_update=True,
        )


@components.component
def Layout(children: list[solara.Element]) -> None:
    """Layout for the pages."""
    padding = "1rem"

    solara.lab.theme.themes.light.primary = Color.primary
    solara.Column(
        gap="0",
        children=[utils.AlertProvider(), Header(), *children],
        style={
            "height": f"calc(100vh - {padding})",
            "padding": f"0 {padding}",
            "overflow": "auto",
        },
    )
