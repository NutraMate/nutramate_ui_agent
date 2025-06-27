"""Output components."""

import base64
from collections.abc import Callable
from pathlib import Path
from typing import Literal, cast

import solara
import solara.lab
from reacton import ipyvuetify as rv

from nutramate_ui_agent.components import Component, component
from nutramate_ui_agent.utils import flatten_style
from nutramate_ui_agent.utils.constants import IMAGES_DIR
from nutramate_ui_agent.utils.decorators import handle_error
from nutramate_ui_agent.utils.file import File
from nutramate_ui_agent.utils.themes import Color, Style

__all__ = [
    "Alert",
    "ConfirmationDialog",
    "Dialog",
    "Image",
    "Logo",
    "Overlay",
    "PDFViewer",
    "ProgressCircular",
    "ProgressOverlay",
    "Section",
    "Tooltip",
]

# ruff: noqa: PLR0913


@component
def Alert(text: str, type_: Literal["success", "info", "warning", "error"]) -> None:
    """Alert component."""
    icons = {
        "success": "mdi-check-circle",
        "info": "mdi-information",
        "warning": "mdi-alert",
        "error": "mdi-close-circle",
    }
    colors = {
        "success": "#2E7D32",
        "info": "#1976D2",
        "warning": "#FF6E00",
        "error": "#B00020",
    }

    with solara.Div(
        style={
            "display": "flex",
            "justify-content": "space-between",
            "align-items": "center",
            "padding": "0.5rem",
            "border-radius": Style.border_radius,
            "box-shadow": "1px 1px 3px 0px rgba(0, 0, 0, 0.2)",
            "background-color": "white",
            "border": f"1px solid {colors[type_]}",
        }
    ):
        with solara.Div():
            rv.Icon(
                children=[icons[type_]],
                style_=f"color: {colors[type_]}",
            )
            solara.Text(text, style={"color": "black", "margin-left": "1rem"})

        solara.IconButton(
            icon_name="mdi-close-circle",
            style={
                "color": colors[type_],
            },
        )


@solara.component_vue("pdf_viewer.vue")
def _PDFViewer(*, base64_data: str | None, style: str) -> None:
    pass


@component
def PDFViewer(file: File, style: dict[str, str] | None = None) -> None:
    """PDF viewer.

    :param file: File to view
    :param style: CSS styles to apply
    """
    router = solara.use_router()
    data = solara.use_reactive(cast("str | None", None))

    @handle_error(router=router)
    def load() -> None:
        data.value = base64.b64encode(file.data).decode()

    solara.lab.use_task(load, dependencies=[file])

    _PDFViewer(base64_data=data.value, style=flatten_style(style))


@component
def Image(path: str | Path, *, style: dict[str, str] | None = None) -> None:
    """Image component.

    :param path: Path to the image, or image name in `IMAGES_DIR`
    :param style: CSS styles to apply
    :raises ValueError: If the image does not exist
    """
    if isinstance(path, str):
        path = IMAGES_DIR / path

    if not path.exists():
        raise ValueError(f"Image '{path}' does not exist")

    value = base64.b64encode(path.read_bytes()).decode()

    rv.Html(
        tag="img",
        style_=flatten_style(style),
        attributes={"src": f"data:image/{path.suffix};base64,{value}"},
    )


@component
def Logo(style: dict[str, str] | None = None) -> None:
    """Render the company logo as an image component.

    :param style: CSS styles to apply to the logo image
    """
    Image("logo.webp", style=style)


@component
def Section(
    *,
    padding: str = Style.gap,
    color: str = "white",
    children: list[Component] | None = None,
    fill: bool = False,
    style: dict[str, str] | None = None,
) -> None:
    """Section component.

    :param padding: Padding of the section.
    :param color: Background color of the section.
    :param children: Children of the section.
    :param fill: Whether to fill the section.
    :param style: Style of the section.
    """
    if style is None:
        style = {}

    style = {
        "display": "flex",
        "flex-direction": "column",
        "justify-content": "space-between",
        "width": "100%",
        "background-color": color,
        "padding": padding,
        "border-radius": Style.border_radius,
        "box-shadow": "1px 1px 3px 0px rgba(0, 0, 0, 0.2)",
        **style,
    }

    if fill:
        style["height"] = "100%"

    solara.Div(children=children, style=style)


@component
def ProgressCircular(
    value: int | None = None, style: dict[str, str] | None = None, **kwargs: object
) -> None:
    """Progress circular component.

    :param value: The progress value between 0 and 100 or None for indeterminate
    :param style: Style of the progress circular component
    :param kwargs: Keyword arguments to pass to the progress circular component
    """
    kwargs = {
        "value": cast("float", value),
        "rotate": 270,
        "size": 100,
        "width": 15,
        "color": Color.primary,
        "indeterminate": value is None,
        "children": [f"{value}%"] if value is not None else [],
        **kwargs,
    }

    if style is None:
        style = {}

    with solara.Column(
        style={
            "width": "100%",
            "display": "flex",
            "justify-content": "center",
            "align-items": "center",
            "font-size": "1.5rem",
            "text-align": "center",
            "font-weight": "bold",
            "background-color": "transparent",
            "color": Color.primary,
            **style,
        }
    ):
        rv.ProgressCircular(
            style_=flatten_style(style),
            **kwargs,  # pyright: ignore[reportArgumentType]
        )


@component
def Overlay(
    *,
    opacity: float | str = 1.0,
    children: list[Component] | None = None,
    style: dict[str, str] | None = None,
) -> None:
    """Overlay component.

    :param opacity: The opacity of the overlay
    :param children: Children of the overlay
    """
    if style is None:
        style = {}

    style = {
        "display": "flex",
        "flex-direction": "column",
        "justify-content": "center",
        "align-items": "center",
        "position": "fixed",
        "top": "0",
        "left": "0",
        "width": "100vw",
        "height": "100vh",
        "background-color": "white",
        "z-index": "9999",
        "opacity": str(opacity),
        **style,
    }
    solara.Div(
        style=style,
        children=children,
    )


@component
def ProgressOverlay(
    *,
    opacity: float | str = 1.0,
    progress: int | None = None,
    message: str | None = None,
) -> None:
    """Overlay with progress component.

    :param opacity: The opacity of the overlay
    :param progress: The progress value between 0 and 100 or None for indeterminate
    :param message: The message to display
    """
    with Overlay(opacity=opacity):
        ProgressCircular(progress)
        if message is not None:
            solara.Text(message, style={"font-size": "1.5rem"})


@component
def Dialog(
    is_open: solara.Reactive[bool],
    *,
    title: str | None = None,
    children: list[Component] | None = None,
    action_buttons: list[Component] | None = None,
    is_persistent: bool = False,
    max_width: str = "500px",
    on_close: Callable[[], None] | None = None,
    **kwargs: object,
) -> None:
    """Create a dialog component.

    :param is_open: The solara reactive object to control
        whether the dialog is open or not.
    :param title: The title of the dialog
    :param children: The contents inside the dialog
    :param action_buttons: The action buttons inside the dialog. When these are clicked,
        the dialog will be closed.
    :param is_persistent: Whether the dialog is persistent or not
    :param max_width: The maximum width of the dialog
    :param on_close: The callback to call when the dialog is closed
    :param kwargs: Additional keyword arguments to pass to the dialog component
    """
    if children is None:
        raise TypeError("'children' cannot be None")

    with rv.Card() as card:
        if title is not None:
            rv.CardTitle(children=[title])

        rv.CardText(children=children)

        if action_buttons is None:
            return

        button_action_name = "on_click"

        def decorator(func: Callable[[], None]) -> Callable[[], None]:
            """Decorate a function such that it closes the dialog after
            the given function is called.

            :param func: The function to decorate
            :return: The decorated function
            """

            def wrapper() -> None:
                func()
                is_open.value = False

            return wrapper

        for button in action_buttons:
            if button_action_name not in button.kwargs:
                button.kwargs[button_action_name] = lambda: None

            button.kwargs[button_action_name] = decorator(
                button.kwargs[button_action_name]  # pyright: ignore[reportUnknownArgumentType]
            )

        with solara.Column(align="end"):
            rv.CardActions(children=action_buttons)

    def on_change(*, value: bool) -> None:
        if on_close is not None and not value:
            on_close()

        is_open.value = value

    rv.Dialog(
        v_model=is_open.value,
        on_v_model=lambda v: on_change(value=v),
        children=[card],
        persistent=is_persistent,
        max_width=max_width,
        **kwargs,  # pyright: ignore[reportArgumentType]
    )


@component
def ConfirmationDialog(
    is_open: solara.Reactive[bool],
    *,
    title: str = "Confirm",
    content: str | Component = "Are you sure you want to proceed?",
    cancel: str | Component = "Cancel",
    on_cancel: Callable[[], None] | None = None,
    is_cancel_disabled: bool = False,
    ok: str | Component = "OK",
    on_ok: Callable[[], None] | None = None,
    is_ok_disabled: bool = False,
    is_persistent: bool = False,
    **kwargs: object,
) -> None:
    """Create a confirmation dialog component.

    :param is_open: The solara reactive object to control
        whether the dialog is open or not.
    :param title: The title of the dialog
    :param content: The content of the dialog
    :param cancel: The cancel button of the dialog
    :param on_cancel: The callback to call when the cancel button is clicked.
        If a component was passed to `cancel`, this will be ignored.
    :param is_cancel_disabled: Whether the cancel button is disabled.
        If a component was passed to `cancel`, this will be ignored
    :param ok: The ok button of the dialog
    :param on_ok: The callback to call when the ok button is clicked.
        If a component was passed to `ok`, this will be ignored.
    :param is_ok_disabled: Whether the ok button is disabled.
        If a component was passed to `ok`, this will be ignored
    :param is_persistent: Whether the dialog is persistent or not
    :param kwargs: Additional keyword arguments to pass to the dialog component
    """
    if isinstance(cancel, str):

        def on_click() -> None:
            if on_cancel is not None:
                on_cancel()

        cancel = cast(
            "Component",
            solara.Button(cancel, disabled=is_cancel_disabled, on_click=on_click),
        )

    if isinstance(ok, str):

        def on_click() -> None:
            if on_ok is not None:
                on_ok()

        ok = cast(
            "Component",
            solara.Button(
                ok,
                color=Color.primary,
                disabled=is_ok_disabled,
                on_click=on_click,
                style={"color": "white"},
            ),
        )

    if isinstance(content, str):
        content = cast("Component", solara.Text(content))

    Dialog(
        is_open,
        title=title,
        children=[content],
        action_buttons=[cancel, ok],
        on_close=on_cancel,
        is_persistent=is_persistent,
        kwargs=kwargs,
    )


@component
def Tooltip(
    tooltip: str | Component,
    children: list[Component] | None = None,
    *,
    open_delay: float = 1,
    **kwargs: object,
) -> None:
    """Create a tooltip component.

    :param tooltip: The content of the tooltip
    :param children: The children of the tooltip component
    :param open_delay: The delay in seconds before the tooltip opens
    :param kwargs: Additional keyword arguments to pass to the tooltip component
    """
    if children is None:
        raise TypeError("'children' cannot be None")

    def set_v_on() -> None:
        for child in children:
            widget = solara.get_widget(child)
            widget.v_on = "tooltip.on"  # pyright: ignore[reportAttributeAccessIssue]

    solara.use_effect(set_v_on, children)

    rv.Tooltip(
        bottom=True,
        v_slots=[
            {
                "name": "activator",
                "variable": "tooltip",
                "children": children,
            }
        ],
        open_delay=open_delay * 1000,
        children=[tooltip],
        **kwargs,  # pyright: ignore[reportArgumentType]
    )
