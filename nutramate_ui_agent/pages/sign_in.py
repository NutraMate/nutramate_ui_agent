"""Sign in page."""

import logging
from collections.abc import Callable
from typing import ParamSpec, TypeVar

import solara

from nutramate_ui_agent import components
from nutramate_ui_agent.api.auth import Token
from nutramate_ui_agent.api.exceptions import InvalidCredentialsError
from nutramate_ui_agent.utils.alert import alert
from nutramate_ui_agent.utils.constants import IMAGES_DIR
from nutramate_ui_agent.utils.decorators import handle_error
from nutramate_ui_agent.utils.themes import Color

logger = logging.getLogger(__name__)

P = ParamSpec("P")
T = TypeVar("T")


@components.page(is_login_required=False)
def Page() -> None:
    """Sign in page component."""
    router = solara.use_router()

    is_loading = solara.use_reactive(value=False)

    username = solara.use_reactive("")
    password = solara.use_reactive("")

    def handle_loading(func: Callable[P, T]) -> Callable[P, T]:
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            is_loading.value = True

            try:
                return func(*args, **kwargs)
            finally:
                is_loading.value = False

        return wrapper

    @handle_error(router=router)
    @handle_loading
    def login() -> None:
        if username.value.strip() == "":
            alert.error("Username is required.")
            return

        if password.value.strip() == "":
            alert.error("Password is required.")
            return

        try:
            Token().login(username=username.value, password=password.value)
        except InvalidCredentialsError:
            alert.error(
                "User Name or Password is incorrect. "
                "Please check your details and try again."
            )
        except Exception:
            alert.error("Something went wrong on our end. Please try again later.")
            logger.exception("")
        else:
            router.push("/")

    with solara.Row(
        gap="0", style={"align-items": "center", "width": "100vw", "height": "100vh"}
    ):
        with solara.Div(
            style={
                "display": "flex",
                "flex-direction": "column",
                "position": "relative",
                "width": "50%",
                "height": "100%",
            }
        ):
            components.Image(
                IMAGES_DIR / "sign_in_background.webp",
                style={
                    "width": "auto",
                    "height": "100%",
                    "object-fit": "cover",
                    "filter": "brightness(50%)",
                },
            )
            components.Logo(
                style={
                    "position": "absolute",
                    "top": "50%",
                    "left": "50%",
                    "transform": "translate(-50%, -50%)",
                    "width": "60%",
                    "height": "auto",
                }
            )

        with solara.Column(style={"width": "50%", "padding": "0 5rem"}):
            solara.Text(
                "Welcome Back!", style={"font-weight": "bold", "font-size": "2rem"}
            )
            solara.Text(
                "Please sign in to continue",
                style={
                    "font-size": "1.2rem",
                },
            )
            with solara.Div(style={"margin": "2rem 0"}):
                solara.InputText(
                    "User Name",
                    on_value=username.set,
                    continuous_update=True,
                    disabled=is_loading.value,
                )
                solara.InputText(
                    "Password",
                    password=True,
                    on_value=password.set,
                    continuous_update=True,
                    disabled=is_loading.value,
                )
            solara.Button(
                "Sign In",
                color=Color.primary,
                block=True,
                x_large=True,
                on_click=login,
                disabled=(
                    username.value.strip() == ""
                    or password.value.strip() == ""
                    or is_loading.value
                ),
                style={
                    "color": "white",
                },
                loading=is_loading.value,
            )
