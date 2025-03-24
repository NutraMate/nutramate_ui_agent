"""Input components."""

import base64
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Any, Self, TypedDict, TypeVar, override

import solara
from reacton import ipyvuetify as rv

import components
from utils import Replaceable, flatten_style
from utils.themes import Color, Style

__all__ = [
    "Checkbox",
    "File",
    "FileDrop",
    "FileUpload",
    "InputInt",
    "InputText",
    "Menu",
    "RequiredInputText",
    "Select",
]

# ruff: noqa: PLR0913

T = TypeVar("T")


@components.component
def _InputTextInnerLabel(
    label: str,
    *,
    value: str | None = None,
    disabled: bool = False,
    on_value: Callable[[str], None] | None = None,
    error: bool = False,
) -> None:
    rv.TextField(
        label=label,
        v_model=value,
        disabled=disabled,
        on_v_model=on_value,
        filled=True,
        dense=True,
        color=Color.primary,
        error=error,
        background_color="white",
        hide_details=True,
        style_=f"border: {Style.border}; border-radius: {Style.border_radius};",
    )


@components.component
def _Label(
    label: str,
    *,
    right_margin: str | None = None,
    disabled: bool = False,
    error: bool = False,
) -> None:
    solara.Text(
        label,
        style={
            "font-size": "0.8rem",
            "white-space": "nowrap",
            "margin-right": right_margin or "0.5rem",
            "color": "red" if not disabled and error else "black",
            "opacity": "0.3" if disabled else "1",
        },
    )


@components.component
def _InputTextOuterLabel(
    label: str,
    *,
    label_right_margin: str | None = None,
    value: str | None = None,
    disabled: bool = False,
    on_value: Callable[[str], None] | None = None,
    error: bool = False,
) -> None:
    with solara.Row(
        gap="0",
        style={
            "width": "100%",
            "align-items": "center",
            "background-color": "transparent",
        },
    ):
        _Label(label, right_margin=label_right_margin, disabled=disabled, error=error)
        _InputTextInnerLabel(
            None, value=value, disabled=disabled, on_value=on_value, error=error
        )


@components.component
def _InputText(
    label: str,
    *,
    label_right_margin: str | None = None,
    value: str | None = None,
    disabled: bool = False,
    outer_label: bool = False,
    on_value: Callable[[str], None] | None = None,
    error: bool = False,
) -> None:
    if outer_label:
        _InputTextOuterLabel(
            label,
            label_right_margin=label_right_margin,
            value=value,
            disabled=disabled,
            on_value=on_value,
            error=error,
        )
    else:
        _InputTextInnerLabel(
            label, value=value, disabled=disabled, on_value=on_value, error=error
        )


@components.component
def InputText(
    label: str,
    *,
    label_right_margin: str | None = None,
    value: str | None = None,
    disabled: bool = False,
    outer_label: bool = False,
    on_value: Callable[[str], None] | None = None,
) -> None:
    """Create an Input Text.

    :param label: Label of the input text
    :param label_right_margin: Right margin of the label
    :param value: Initial value of the input text
    :param disabled: Whether the input text is disabled
    :param outer_label: Whether the label is outside the input text
    :param on_value: Function to call when the input text changes
    """
    reactive_value = solara.use_reactive(value or "")

    def on_change(value: str) -> None:
        reactive_value.value = value

        if on_value:
            on_value(value)

    _InputText(
        label,
        label_right_margin=label_right_margin,
        value=reactive_value.value,
        disabled=disabled,
        outer_label=outer_label,
        on_value=on_change,
    )


@components.component
def RequiredInputText(
    label: str,
    *,
    label_right_margin: str | None = None,
    value: str | None = None,
    disabled: bool = False,
    outer_label: bool = False,
    on_value: Callable[[str], None] | None = None,
) -> None:
    """Input text component that is required.

    :param label: Label of the input text
    :param label_right_margin: Right margin of the label
    :param value: Initial value of the input text
    :param disabled: Whether the input text is disabled
    :param outer_label: Whether the label is outside the input text
    :param on_value: Function to call when the input text changes
    """
    reactive_value = solara.use_reactive(value or "")
    error = solara.use_reactive(len(reactive_value.value.strip()) == 0)

    def on_change(value: str) -> None:
        reactive_value.value = value

        error.value = len(value.strip()) == 0

        if on_value:
            on_value(value)

    _InputText(
        label + "*",
        label_right_margin=label_right_margin,
        value=reactive_value.value,
        disabled=disabled,
        outer_label=outer_label,
        on_value=on_change,
        error=error.value,
    )


@components.component
def InputInt(
    label: str,
    *,
    label_right_margin: str | None = None,
    value: int | None = None,
    disabled: bool = False,
    outer_label: bool = False,
    on_value: Callable[[int], None] | None = None,
) -> None:
    """Create an Input Int.

    :param label: Label of the input int
    :param label_right_margin: Right margin of the label
    :param value: Initial value of the input int
    :param disabled: Whether the input int is disabled
    :param outer_label: Whether the label is outside the input int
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
        label_right_margin=label_right_margin,
        value=str(reactive_value.value),
        disabled=disabled,
        outer_label=outer_label,
        on_value=on_change,
    )


@components.component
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
    if style is None:
        style = {}

    style = {
        "margin": "0",
        **style,
    }

    rv.Checkbox(
        label=label,
        disabled=disabled,
        v_model=value,
        on_v_model=on_value,
        color=Color.primary,
        hide_details=True,
        style_=flatten_style(style),
    )


class _File(TypedDict):
    """A file."""

    name: str
    size: int
    type: str
    data: str


class File(Replaceable):
    """A file."""

    @override
    def __init__(
        self,
        *,
        name: str = "",
        size: int = 0,
        type_: str = "",
        data: bytes | Path = b"",
    ) -> None:
        """Create a file.

        :param name: Name of the file
        :param size: Size of the file in bytes
        :param type_: Type of the file, e.g. "image/png"
        :param data: Binary data of the file or Path to the file
        """
        self._name = name
        self._size = size
        self._type = type_
        self._data = data

    @property
    def name(self) -> str:
        """Get the name of the file."""
        return self._name

    @property
    def size(self) -> int:
        """Get the size of the file."""
        return self._size

    @property
    def type(self) -> str:
        """Get the type of the file."""
        return self._type

    @property
    def data(self) -> bytes:
        """Get the data of the file."""
        return self._data if isinstance(self._data, bytes) else self._data.read_bytes()

    @override
    def replace(self, **changes: dict[str, Any]) -> Self:
        kwargs = {
            "name": changes.get("name", self._name),
            "size": changes.get("size", self._size),
            "type_": changes.get("type", self._type),
            "data": changes.get("data", self._data),
        }

        return type(self)(**kwargs)

    @override
    def __str__(self) -> str:
        return (
            f"{self.__class__.__name__}(name={self._name}, size={self._size}, "
            f"type={self._type})"
        )

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, File):
            return False

        return (
            self._name == other._name
            and self._size == other._size
            and self._type == other._type
            and self._data == other._data
        )

    @override
    def __hash__(self) -> int:
        return hash((self._name, self._size, self._type, self._data))


@solara.component_vue("file_drop.vue")
def _FileDrop(
    *,
    accept: str,
    color: str,
    event_on_change: Callable[[list[_File]], None],
) -> None:
    pass


@components.component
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
                type_=f["type"],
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
def _FileUpload(
    *,
    accept: str,
    color: str,
    event_on_change: Callable[[list[_File]], None],
    multiple: bool,
    children: list[solara.Element],
    style: str = "",
) -> None:
    pass


@components.component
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
                type_=f["type"],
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
        style=flatten_style(style),
    )


@solara.component_vue("menu.vue")
def _Menu(
    *,
    activator: solara.Element,
    children: list[solara.Element],
    show_menu: bool,
    disabled: bool,
    on_show_menu: Callable[[bool], None],
    close_on_content_click: bool,
    open_on_click: bool,
    persistent: bool,
) -> None:
    pass


@components.component
def Menu(
    activator: solara.Element,
    *,
    children: list[solara.Element],
    show_menu: bool = False,
    disabled: bool = False,
    on_open: Callable[[], None] | None = None,
    on_close: Callable[[], None] | None = None,
    close_on_content_click: bool = True,
    open_on_click: bool = True,
    persistent: bool = False,
) -> None:
    """Create a menu component that shows a menu at the position of the activator.

    :param activator: The overlay's activator
    :param children: Menu items
    :param disabled: Removes the ability to click or target the component
    :param show_menu: Weather to show the menu or not
    :param on_open: Function to be called when the menu is opened
    :param on_close: Function to be called when the menu is closed
    :param close_on_content_click: Whether to close the menu when clicking on the
        content
    :param open_on_hover: Whether to open the menu while hovering the activator
    :param open_on_click: Whether to open the menu when clicking the activator
    :param persistent: Whether to keep the menu open even when clicking outside of the
        element or pressing the escape key
    """

    def on_show_menu(*, value: bool) -> None:
        if value and on_open:
            on_open()

        if not value and on_close:
            on_close()

    _Menu(
        activator=activator,
        children=children,
        show_menu=show_menu,
        disabled=disabled,
        on_show_menu=lambda value: on_show_menu(value=value),
        close_on_content_click=close_on_content_click,
        open_on_click=open_on_click,
        persistent=persistent,
    )


@components.component
def _SelectInnerLabel(
    label: str | None,
    *,
    index: int,
    values: Sequence[T],
    on_value: Callable[[int, T], None],
    disabled: bool = False,
    style: dict[str, str] | None = None,
    **kwargs: dict[str, Any],
) -> None:
    index_reactive = solara.use_reactive(index)
    value_reactive = solara.use_reactive(
        {"title": str(values[index_reactive.value]), "index": index_reactive.value}
        if len(values) > 0
        else None
    )

    if style is None:
        style = {}

    style = {
        "border": Style.border,
        "border-radius": Style.border_radius,
        **style,
    }

    kwargs = {
        "hide_details": True,
        "color": Color.primary,
        "filled": True,
        "style_": flatten_style(style),
        **kwargs,
    }

    select = rv.Select(
        label=label,
        disabled=disabled,
        v_model=value_reactive.value,
        items=[
            value_reactive.value
            if i == index_reactive.value
            else {
                "title": str(v),
                "index": i,
            }
            for i, v in enumerate(values)
        ],
        item_text="title",
        item_value="index",
        **kwargs,
    )

    def on_update(index: int) -> None:
        index_reactive.value = index
        value_reactive.value = values[index]

        on_value(index, values[index])

    rv.use_event(
        select,
        "input",
        lambda *args: on_update(args[2]),
    )


@components.component
def _SelectOuterLabel(
    label: str,
    *,
    label_right_margin: str | None = None,
    index: int,
    values: Sequence[T],
    on_value: Callable[[int, T], None],
    disabled: bool = False,
    style: dict[str, str] | None = None,
    **kwargs: dict[str, Any],
) -> None:
    with solara.Row(
        gap="0",
        style={
            "width": "100%",
            "align-items": "center",
            "background-color": "transparent",
        },
    ):
        _Label(label, right_margin=label_right_margin, disabled=disabled)
        _SelectInnerLabel(
            None,
            index=index,
            values=values,
            on_value=on_value,
            disabled=disabled,
            style=style,
            **kwargs,
        )


@components.component
def Select(
    label: str,
    *,
    label_right_margin: str | None = None,
    index: int,
    values: Sequence[T],
    on_value: Callable[[int, T], None],
    disabled: bool = False,
    outer_label: bool = False,
    style: dict[str, str] | None = None,
    **kwargs: dict[str, Any],
) -> None:
    """Create a select component.

    :param label: Label of the select
    :param label_right_margin: Right margin of the label
    :param index: The index of the selected value
    :param values: List of selectable values
    :param on_value: Function to call when the select item changes
    :param disabled: Whether the component is disabled or not
    :param outer_label: Whether the label is outside the select
    :param style: Style of the component
    :param kwargs: Additional keyword arguments to pass to the component
    """
    if outer_label:
        _SelectOuterLabel(
            label=label,
            label_right_margin=label_right_margin,
            index=index,
            values=values,
            on_value=on_value,
            disabled=disabled,
            style=style,
            **kwargs,
        )
    else:
        _SelectInnerLabel(
            label=label,
            index=index,
            values=values,
            on_value=on_value,
            disabled=disabled,
            style=style,
            **kwargs,
        )
