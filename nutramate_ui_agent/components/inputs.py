"""Input components."""

import base64
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import TypedDict

import solara
from attr import dataclass
from reacton import ipyvuetify as rv

from utils.themes import Color, Style


@solara.component
def _InputText(
    label: str,
    *,
    value: str | None = None,
    disabled: bool = False,
    on_value: Callable[[str], None] | None = None,
    error: str | None = None,
) -> None:
    rv.TextField(
        label=label,
        v_model=value,
        disabled=disabled,
        on_v_model=on_value,
        filled=True,
        color=Color.primary,
        error=bool(error),
        background_color="white",
        hide_details=True,
        style_=f"border: {Style.border}; border-radius: {Style.border_radius};",
    )


@solara.component
def InputText(
    label: str,
    *,
    value: str | None = None,
    disabled: bool = False,
    on_value: Callable[[str], None] | None = None,
) -> None:
    """Create an Input Text.

    :param label: Label of the input text
    :param value: Initial value of the input text
    :param disabled: Whether the input text is disabled
    :param on_value: Function to call when the input text changes
    """
    _InputText(label, value=value, disabled=disabled, on_value=on_value)


@solara.component
def RequiredInputText(
    label: str,
    *,
    value: str | None = None,
    disabled: bool = False,
    on_value: Callable[[str], None] | None = None,
) -> None:
    """Input text component that is required.

    :param label: Label of the input text
    :param value: Initial value of the input text
    :param disabled: Whether the input text is disabled
    :param on_value: Function to call when the input text changes
    """
    required_message = f"'{label}' is required"

    reactive_value = solara.use_reactive(value or "")
    error = solara.use_reactive(required_message if not label.strip() else "")

    def handle_error() -> None:
        if reactive_value.value.strip():
            error.value = ""
            return

        error.value = required_message

    solara.use_effect(handle_error, [reactive_value.value])

    def on_change(value: str) -> None:
        reactive_value.value = value

        if on_value:
            on_value(value)

    _InputText(
        label + "*",
        value=reactive_value.value,
        disabled=disabled,
        on_value=on_change,
        error=error.value,
    )


@solara.component
def InputInt(
    label: str,
    *,
    value: int | None = None,
    disabled: bool = False,
    on_value: Callable[[int], None] | None = None,
) -> None:
    """Create an Input Int.

    :param label: Label of the input int
    :param value: Initial value of the input int
    :param disabled: Whether the input int is disabled
    :param on_value: Function to call when the input int changes
    """
    reactive_value = solara.use_reactive(value if value is not None else 0)
    reactive_value: solara.Reactive[int]

    def on_change(value: str) -> None:
        value = "".join(filter(str.isdigit, value))

        reactive_value.value = "\u200b"  # Forcibly trigger state update
        reactive_value.value = int(value) if value else 0

        if on_value:
            on_value(int(value) if value else 0)

    InputText(
        label + "*",
        value=str(reactive_value.value),
        disabled=disabled,
        on_value=on_change,
    )


@solara.component
def Checkbox(
    label: str,
    *,
    value: bool | None = None,
    disabled: bool = False,
    on_value: Callable[[bool], None] | None = None,
    style: dict[str, str] | None = None,
) -> None:
    """Create a checkbox.

    :param label: Label of the checkbox
    :param value: Initial value of the checkbox
    :param disabled: Whether the checkbox is disabled
    :param on_value: Function to call when the checkbox changes
    :param style: Style of the checkbox
    """
    style = "; ".join([f"{k}: {v}" for k, v in style.items()]) if style else ""
    rv.Checkbox(
        label=label,
        disabled=disabled,
        v_model=value,
        on_v_model=on_value,
        color=Color.primary,
        hide_details=True,
        style_="margin: 0; " + style,
    )


class _File(TypedDict):
    """A file."""

    name: str
    size: int
    type: str
    data: str


@dataclass(frozen=True)
class File:
    """A file."""

    name: str = ""
    size: int = 0
    type: str = ""
    _data: bytes | Path = b""

    @property
    def data(self) -> bytes:
        """Get the data of the file."""
        return self._data if isinstance(self._data, bytes) else self._data.read_bytes()


@solara.component_vue("file_drop.vue")
def _FileDrop(
    *,
    accept: str,
    color: str,
    event_on_change: Callable[[list[_File]], None],
) -> None:
    pass


@solara.component
def FileDrop(
    *,
    file_types: Iterable[str],
    on_change: Callable[[list[File]], None] | None = None,
) -> None:
    """Create a file drop component.

    :param file_types: File types to accept.
    :param on_change: Function to call when the files are given
    """

    def _on_change(files: list[_File]) -> None:
        if not on_change:
            return

        files = [
            File(
                name=f["name"],
                size=f["size"],
                type=f["type"],
                data=base64.b64decode(f["data"]),
            )
            for f in files
        ]

        on_change(files)

    _FileDrop(
        accept=", ".join(file_types),
        color=Color.primary,
        event_on_change=_on_change,
    )


@solara.component_vue("file_upload.vue")
def _FileUpload(  # noqa: PLR0913
    *,
    accept: str,
    color: str,
    event_on_change: Callable[[list[_File]], None],
    multiple: bool,
    children: list[solara.Element],
    style: str = "",
) -> None:
    pass


@solara.component
def FileUpload(
    *,
    file_types: Iterable[str],
    on_change: Callable[[list[File]], None],
    multiple: bool = True,
    children: list[solara.Element],
    style: dict[str, str] | None = None,
) -> None:
    """Create a file upload component.

    :param file_types: File types to accept.
    :param on_change: Function to call when the files are given
    :param multiple: Whether to allow multiple files
    :param children: Children of the component=
    :param style: Style of the component
    """

    def _on_change(files: list[_File]) -> None:
        if not on_change:
            return

        files = [
            File(
                name=f["name"],
                size=f["size"],
                type=f["type"],
                data=base64.b64decode(f["data"]),
            )
            for f in files
        ]

        on_change(files)

    _FileUpload(
        accept=", ".join(file_types),
        color=Color.primary,
        multiple=multiple,
        event_on_change=_on_change,
        children=children,
        style=" ;".join(f"{k}: {v}" for k, v in style.items()) if style else "",
    )


__all__ = [
    "Checkbox",
    "File",
    "FileDrop",
    "FileUpload",
    "InputInt",
    "InputText",
    "RequiredInputText",
]
