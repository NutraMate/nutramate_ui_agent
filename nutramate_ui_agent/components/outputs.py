"""Output components."""

import base64
from pathlib import Path
from typing import Literal

import solara
from reacton import ipyvuetify as rv

from utils.themes import Style


@solara.component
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


@solara.component
def PDFViewer(data: bytes | str, style: dict[str, str] | None = None) -> None:
    """PDF viewer.

    :param data: PDF data in bytes or base64 encoded string
    :param style: CSS styles to apply
    """
    if isinstance(data, bytes):
        data = base64.b64encode(data).decode()

    style = (
        "; ".join([f"{key}: {value}" for key, value in style.items()]) if style else ""
    )

    solara.HTML(
        "iframe",
        attributes={
            "src": f"data:application/pdf;base64,{data}",
        },
        style=style,
    )


@solara.component
def Image(path: str | Path, style: dict[str, str] | None = None) -> None:
    """Image component.

    :param path: Path to the image
    :param style: CSS styles to apply
    """
    path = Path(path)
    value = base64.b64encode(path.read_bytes()).decode()

    solara.HTML(
        "img",
        style=style,
        attributes={"src": f"data:image/{path.suffix};base64,{value}"},
    )


@solara.component
def Section(
    *,
    padding: str = Style.gap,
    color: str = "white",
    children: solara.Any | None = None,
    fill: bool = False,
) -> None:
    """Section component.

    :param padding: Padding of the section.
    :param color: Background color of the section.
    :param children: Children of the section.
    :param fill: Whether to fill the section.
    """
    style = {
        "display": "flex",
        "flex-direction": "column",
        "justify-content": "space-between",
        "width": "100%",
        "background-color": color,
        "padding": padding,
        "border-radius": Style.border_radius,
        "box-shadow": "1px 1px 3px 0px rgba(0, 0, 0, 0.2)",
    }

    if fill:
        style["height"] = "100%"

    solara.Div(children=children, style=style)


@solara.component
def DataTableRow(children: list[solara.Element | str]) -> None:
    """DataTableRow component.

    :param children: Children of the row.
    """
    with rv.Html(tag="tr"):
        for child in children:
            rv.Html(
                tag="td",
                children=[child if isinstance(child, solara.Element) else str(child)],
            )


@solara.component
def DataTable(
    headers: list[str],
    children: list[DataTableRow],
    style: dict[str, str] | None = None,
) -> None:
    """DataTable component.

    :param headers: List of headers
    :param rows: List of rows
    :param style: CSS styles to apply
    :raises ValueError: If the number of headers does not match the number of columns
         in each row.
    """
    if style is None:
        style = {}

    style["height"] = "100%"

    rv.DataTable(
        headers=[{"text": h, "value": h} for h in headers],
        items=list(range(len(children))),
        fixed_header=True,
        v_slots=[{"name": "body", "children": rv.Html(tag="tbody", children=children)}],
        style_="; ".join([f"{k}: {v}" for k, v in style.items()]),
    )
