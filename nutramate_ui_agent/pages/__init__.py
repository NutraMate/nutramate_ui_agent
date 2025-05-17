"""Layout for the pages."""

import logging
from collections.abc import Callable
from typing import ParamSpec, TypeVar

import solara
import solara.lab
from dotenv import load_dotenv
from reacton import ipyvuetify as rv

from nutramate_ui_agent import components
from nutramate_ui_agent.api import auth, email_
from nutramate_ui_agent.scripts.token import TokenProvider
from nutramate_ui_agent.utils import listeners
from nutramate_ui_agent.utils.alert import AlertProvider, alert
from nutramate_ui_agent.utils.constants import (
    ERROR_URL,
    INIT_URL,
    NOT_FOUND_URL,
    SIGN_IN_URL,
)
from nutramate_ui_agent.utils.decorators import component, handle_error
from nutramate_ui_agent.utils.themes import Color

if not load_dotenv():
    raise RuntimeError("Failed to load environment variables")

P = ParamSpec("P")
T = TypeVar("T")

logger = logging.getLogger(__name__)


HEADER_EXCLUDE_PATHS = {INIT_URL, SIGN_IN_URL, NOT_FOUND_URL, ERROR_URL}


@component
def Header() -> None:
    """Header of the page."""
    router = solara.use_router()
    is_sidebar_opened = solara.use_reactive(value=False)
    is_dialog_opened = solara.use_reactive(value=False)

    is_button_disabled = solara.use_reactive(value=False)
    is_loading = solara.use_reactive(value=False)

    feedback = solara.use_reactive("")

    solara.use_effect(
        lambda: is_button_disabled.set(not feedback.value.strip()), [feedback.value]
    )

    def _handle_error(func: Callable[P, T]) -> Callable[P, T]:
        return handle_error(router)(func)

    @_handle_error
    def send_feedback() -> None:
        is_loading.value = True
        is_button_disabled.value = True

        try:
            email_.send(feedback.value)
        except Exception:
            alert.error("Something went wrong on our end. Please try again later.")
            logger.exception("")
        else:
            alert.success("Thank you for your feedback!")
        finally:
            is_loading.value = False
            is_button_disabled.value = False

    @_handle_error
    def logout() -> None:
        auth.logout()
        router.push(SIGN_IN_URL)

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
        with (
            rv.NavigationDrawer(
                absolute=True,
                v_model=is_sidebar_opened.value,
                on_v_model=is_sidebar_opened.set,
                temporary=True,
            ),
            solara.Div(
                style={
                    "display": "flex",
                    "flex-direction": "column-reverse",
                    "width": "100%",
                    "height": "100%",
                    "padding": "1rem",
                    "gap": "1rem",
                }
            ),
        ):
            solara.Button(
                "Sign out",
                outlined=True,
                color="error",
                on_click=logout,
            )

            solara.Button(
                "Feedback",
                outlined=True,
                color=Color.primary,
                on_click=lambda: is_dialog_opened.set(True),
            ).meta(ref="feedback_button")

        with solara.Div(
            style={
                "width": "33%",
                "display": "flex",
                "justify-content": "flex-start",
            }
        ):
            solara.IconButton(
                "mdi-menu",
                on_click=lambda: is_sidebar_opened.set(True),
                x_large=True,
            )

        with solara.Link(
            "/",
            style={
                "width": "20%",
                "display": "flex",
                "justify-content": "center",
            },
        ):
            logo = components.Logo(
                style={
                    "width": "100%",
                    "height": "auto",
                },
            )

            def on_click() -> None:
                for func in listeners.get_on_home_listeners():
                    func()

            rv.use_event(logo, "click", lambda *_: on_click())  # pyright: ignore[reportUnknownLambdaType]

        solara.Text(
            "Empowering pharmacies with AI",
            style={
                "text-align": "right",
                "font-size": "1.2rem",
                "font-weight": "bold",
                "color": Color.primary,
                "width": "33%",
            },
        )

    with components.Dialog(
        is_dialog_opened,
        title="Share Feedback",
        action_buttons=[
            solara.Button(
                "Cancel",
                disabled=is_loading.value,
            ),
            solara.Button(
                "Send",
                color=Color.primary,
                disabled=is_button_disabled.value,
                loading=is_loading.value,
                style={
                    "color": "white",
                },
                on_click=send_feedback,
            ),
        ],  # pyright: ignore[reportArgumentType]
        on_close=lambda: feedback.set(""),
        is_persistent=is_loading.value,
    ):
        solara.InputTextArea(
            "Your message",
            value=feedback.value,
            on_value=feedback.set,
            disabled=is_loading.value,
            continuous_update=True,
        )


@component
def Layout(children: list[components.Component]) -> None:
    """Layout for the pages."""
    router = solara.use_router()
    padding = "1rem"

    solara.lab.theme.themes.light.primary = Color.primary

    components = [TokenProvider(), AlertProvider()]

    if router.path not in HEADER_EXCLUDE_PATHS:
        components.append(Header())
    else:
        padding = "0px"

    components.extend(children)

    solara.Column(
        gap="0",
        children=components,
        style={
            "height": f"calc(100vh - {padding})",
            "padding": f"0 {padding}",
            "overflow": "auto",
        },
    )
