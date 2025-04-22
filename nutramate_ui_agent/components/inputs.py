"""Input components."""

import base64
from collections.abc import Callable, Iterable, Sequence
from typing import TypedDict, TypeVar, cast

import solara
from reacton import ipyvuetify as rv
from reacton.core import Element

from nutramate_ui_agent import components
from nutramate_ui_agent.utils import flatten_style
from nutramate_ui_agent.utils.file import File
from nutramate_ui_agent.utils.themes import Color, Style

__all__ = [
    "Checkbox",
    "Combobox",
    "FileDrop",
    "FileUpload",
    "InputInt",
    "InputText",
    "Label",
    "Menu",
    "RadioGroup",
    "RequiredInputText",
    "Select",
]

# ruff: noqa: PLR0913

T = TypeVar("T")


@components.component
def _TextField(
    label: str | None,
    *,
    value: str | None = None,
    disabled: bool = False,
    on_value: Callable[[str], None] | None = None,
    error: bool = False,
) -> None:
    rv.TextField(
        label=label,  # pyright: ignore[reportArgumentType]
        v_model=value,
        disabled=disabled,
        on_v_model=on_value,  # pyright: ignore[reportArgumentType]
        filled=True,
        dense=True,
        color=Color.primary,
        error=error,
        background_color="white",
        hide_details=True,
        style_=f"border: {Style.border}; border-radius: {Style.border_radius};",
    )


@components.component
def Label(
    label: str,
    *,
    right_margin: str | None = None,
    disabled: bool = False,
    error: bool = False,
    style: dict[str, str] | None = None,
) -> None:
    """Create a label.

    :param label: The text of the label
    :param right_margin: The right margin of the label
    :param disabled: Whether to display the label as disabled state or not
    :param error: Whether to display the label as error state or not
    """
    if style is None:
        style = {}

    style = {
        "font-size": "0.8rem",
        "white-space": "nowrap",
        "margin-right": right_margin or "0.5rem",
        "color": Color.error if not disabled and error else "black",
        "opacity": "0.3" if disabled else "1",
        **style,
    }

    solara.Text(
        label,
        style=style,
    )


@components.component
def _InputText(
    label: str | None,
    *,
    label_right_margin: str | None = None,
    value: str | None = None,
    disabled: bool = False,
    outer_label: bool = False,
    on_value: Callable[[str], None] | None = None,
    error: bool = False,
) -> None:
    if outer_label and label is not None:
        with solara.Row(
            gap="0",
            style={
                "width": "100%",
                "align-items": "center",
                "background-color": "transparent",
            },
        ):
            Label(
                label, right_margin=label_right_margin, disabled=disabled, error=error
            )
            _TextField(
                None, value=value, disabled=disabled, on_value=on_value, error=error
            )
    else:
        _TextField(
            label, value=value, disabled=disabled, on_value=on_value, error=error
        )


@components.component
def InputText(
    label: str | None,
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
    label: str | None,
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
        label + "*" if label is not None else None,
        label_right_margin=label_right_margin,
        value=reactive_value.value,
        disabled=disabled,
        outer_label=outer_label,
        on_value=on_change,
        error=error.value,
    )


@components.component
def InputInt(
    label: str | None,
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
    reactive_value: solara.Reactive[int] = solara.use_reactive(
        value if value is not None else 0
    )

    def on_change(value: str) -> None:
        value = "".join(filter(str.isdigit, value))

        # Forcibly trigger state update
        reactive_value.value = "\u200b"  # type: ignore[assignment]

        reactive_value.value = int(value) if value else 0

        if on_value:
            on_value(int(value) if value else 0)

    InputText(
        label + "*" if label is not None else None,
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
        "text-wrap": "nowrap",
        **style,
    }

    rv.Checkbox(
        label=label,
        disabled=disabled,
        v_model=value,
        on_v_model=on_value,  # pyright: ignore[reportArgumentType]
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

        new_files = [
            File(
                name=f["name"],
                size=f["size"],
                type_=f["type"],
                data=base64.b64decode(f["data"]),
            )
            for f in files
        ]

        on_change(new_files)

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
    children: list[Element[None]],
    style: str = "",
) -> None:
    pass


@components.component
def FileUpload(
    *,
    file_types: Iterable[str],
    on_change: Callable[[list[File]], None],
    multiple: bool = True,
    children: list[Element[None]] | None = None,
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
        new_files = [
            File(
                name=f["name"],
                size=f["size"],
                type_=f["type"],
                data=base64.b64decode(f["data"]),
            )
            for f in files
        ]

        on_change(new_files)

    if children is None:
        raise TypeError("'children' cannot be None")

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
    activator: Element[None],
    children: list[Element[None]],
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
    activator: Element[None],
    *,
    children: list[Element[None]] | None = None,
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

    if children is None:
        raise TypeError("'children' cannot be None")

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
def _Select(
    label: str | None,
    *,
    index: int,
    values: Sequence[T],
    on_value: Callable[[int, T], None],
    disabled: bool = False,
    style: dict[str, str] | None = None,
    **kwargs: object,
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
        "dense": True,
        "background_color": "white",
        "style_": flatten_style(style),
        **kwargs,
    }

    def on_update(index: int) -> None:
        index_reactive.value = index
        value_reactive.value = {
            "title": str(values[index_reactive.value]),
            "index": index_reactive.value,
        }

        on_value(index, values[index])

    rv.Select(
        label=label,  # pyright: ignore[reportArgumentType]
        disabled=disabled,
        v_model=value_reactive.value,
        on_v_model=on_update,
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
        **kwargs,  # pyright: ignore[reportArgumentType]
    )


@components.component
def Select(
    label: str | None,
    *,
    label_right_margin: str | None = None,
    index: int,
    values: Sequence[T],
    on_value: Callable[[int, T], None],
    disabled: bool = False,
    outer_label: bool = False,
    style: dict[str, str] | None = None,
    **kwargs: object,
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
    if outer_label and label is not None:
        with solara.Row(
            gap="0",
            style={
                "width": "100%",
                "align-items": "center",
                "background-color": "transparent",
            },
        ):
            Label(label, right_margin=label_right_margin, disabled=disabled)
            _Select(
                None,
                index=index,
                values=values,
                on_value=on_value,
                disabled=disabled,
                style=style,
                **kwargs,
            )
    else:
        _Select(
            label=label,
            index=index,
            values=values,
            on_value=on_value,
            disabled=disabled,
            style=style,
            **kwargs,
        )


@components.component
def _Combobox(
    label: str | None,
    *,
    values: Sequence[str],
    disabled: bool = False,
    on_value: Callable[[str], None],
    style: dict[str, str] | None = None,
    **kwargs: object,
) -> None:
    if style is None:
        style = {}

    style = {
        "border": Style.border,
        "border-radius": Style.border_radius,
        **style,
    }

    kwargs = {
        "hide_details": True,
        "dense": True,
        "color": Color.primary,
        "filled": True,
        "background_color": "white",
        "auto_select_first": True,
        "style_": flatten_style(style),
        **kwargs,
    }

    combobox = rv.Combobox(
        label=label,  # pyright: ignore [reportArgumentType]
        disabled=disabled,
        items=list(values),
        **kwargs,  # pyright: ignore [reportArgumentType]
    )

    rv.use_event(combobox, "input", lambda *args: on_value(cast("str", args[2])))  # pyright: ignore[reportUnknownLambdaType]


@components.component
def Combobox(
    label: str | None,
    *,
    label_right_margin: str | None = None,
    values: Sequence[str],
    on_value: Callable[[str], None],
    disabled: bool = False,
    outer_label: bool = False,
    style: dict[str, str] | None = None,
    **kwargs: object,
) -> None:
    """Create a combobox component.

    :param label: Label of the combobox
    :param label_right_margin: Right margin of the label
    :param index: The index of the selected value
    :param values: List of selectable values
    :param on_value: Function to call when the combobox item changes
    :param disabled: Whether the component is disabled or not
    :param outer_label: Whether the label is outside the combobox
    :param style: Style of the component
    :param kwargs: Additional keyword arguments to pass to the component
    """
    if outer_label and label is not None:
        with solara.Row(
            gap="0",
            style={
                "width": "100%",
                "align-items": "center",
                "background-color": "transparent",
            },
        ):
            Label(label, right_margin=label_right_margin, disabled=disabled)
            _Combobox(
                None,
                values=values,
                on_value=on_value,
                disabled=disabled,
                style=style,
                **kwargs,
            )
    else:
        _Combobox(
            label=label,
            values=values,
            on_value=on_value,
            disabled=disabled,
            style=style,
            **kwargs,
        )


@components.component
def RadioGroup(
    *,
    values: Sequence[str],
    on_value: Callable[[int, str], None],
    index: int = 0,
    horizontal: bool = False,
    disabled: bool = False,
    style: dict[str, str] | None = None,
    radio_style: dict[str, str] | None = None,
) -> None:
    """Create a radio group component.

    :param values: List of selectable values
    :param on_value: Function to call when the radio button is clicked
    :param index: The index of the selected radio button
    :param horizontal: Whether the radio buttons line up horizontally or not
    :param disabled: Whether the component is disabled or not
    :param style: Style of the component
    :param radio_style: Style of the radio buttons
    """
    index_reactive = solara.use_reactive(index)
    values_reactive = solara.use_reactive(values)

    if style is None:
        style = {}

    if radio_style is None:
        radio_style = {}

    style = {
        "margin": "0",
        "padding": "0",
        **style,
    }

    radio_style = {
        "white-space": "nowrap",
        **radio_style,
    }

    def on_update(index: int) -> None:
        index_reactive.value = index
        on_value(index, values[index])

    with (
        rv.RadioGroup(
            row=True,
            color=Color.primary,
            disabled=disabled,
            v_model=index_reactive.value,
            on_v_model=on_update,
            hide_details=True,
            style_=flatten_style(style),
        ),
        solara.Div(
            style={
                "display": "flex",
                "flex-direction": "row" if horizontal else "column",
            }
        ),
    ):
        for i, value in enumerate(values_reactive.value):
            rv.Radio(
                label=value,
                value=i,
                color=Color.primary,
                style_=flatten_style(radio_style),
            )
