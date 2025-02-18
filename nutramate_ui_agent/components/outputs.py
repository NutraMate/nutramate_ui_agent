"""Output components."""

import base64
from typing import Literal

import solara
from reacton import ipyvuetify as rv


@solara.component
def Alert(
    text: str,
    type_: Literal["success", "info", "warning", "error"]
) -> None:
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
            "border-radius": "0.2rem",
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
            })

@solara.component
def PDFViewer(data: bytes | str, style: dict[str, str] | None = None) -> None:
    """PDF viewer.

    :param data: PDF data in bytes or base64 encoded string
    :param style: CSS styles to apply
    """
    if isinstance(data, bytes):
        data = base64.b64encode(data).decode()

    style = ("; ".join([f"{key}: {value}" for key, value in style.items()])
             if style else "")

    solara.HTML(
        "iframe",
        attributes={
            "src": f"data:application/pdf;base64,{data}",
        },
        style=style,
    )
