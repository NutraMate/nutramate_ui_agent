"""Output components."""

import base64
from pathlib import Path
from typing import Literal

import solara
from reacton import ipyvuetify as rv
from reacton.core import Component

from nutramate_ui_agent import components
from nutramate_ui_agent.utils import flatten_style
from nutramate_ui_agent.utils.themes import Color, Style

__all__ = [
    "Alert",
    "Image",
    "Overlay",
    "PDFViewer",
    "ProgressCircular",
    "ProgressOverlay",
    "Section",
]

# ruff: noqa: PLR0913


@components.component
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
def _PDFViewer(*, base64_data: str, style: str) -> None:
    pass


@components.component
def PDFViewer(data: bytes | str, style: dict[str, str] | None = None) -> None:
    """PDF viewer.

    :param data: PDF data in bytes or base64 encoded string
    :param style: CSS styles to apply
    """
    if isinstance(data, bytes):
        data = base64.b64encode(data).decode()

    _PDFViewer(base64_data=data, style=flatten_style(style))


@components.component
def Image(path: str | Path, style: dict[str, str] | None = None) -> None:
    """Image component.

    :param path: Path to the image
    :param style: CSS styles to apply
    """
    path = Path(path)
    value = base64.b64encode(path.read_bytes()).decode()

    rv.Html(
        tag="img",
        style_=flatten_style(style),
        attributes={"src": f"data:image/{path.suffix};base64,{value}"},
    )


@components.component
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


@components.component
def ProgressCircular(value: int | None = None) -> None:
    """Progress circular component.

    :param value: The progress value between 0 and 100 or None for indeterminate
    """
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
        }
    ):
        rv.ProgressCircular(
            value=value,
            rotate=270,
            size=100,
            width=15,
            color=Color.primary,
            indeterminate=value is None,
            children=[f"{value}%"] if value is not None else [],
        )


@components.component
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


@components.component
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
