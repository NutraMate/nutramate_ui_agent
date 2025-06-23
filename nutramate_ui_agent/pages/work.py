"""Page to update and send the prescriptions to Kroll."""

import logging
import time
from collections.abc import Callable, Iterable, Iterator, Sequence
from threading import Lock
from typing import ParamSpec, TypeVar, cast

import solara
import solara.lab
from reacton import ipyvuetify as rv

from nutramate_ui_agent import components
from nutramate_ui_agent.api import kroll, prescription, scanner, storage
from nutramate_ui_agent.api.auth import Token
from nutramate_ui_agent.api.exceptions import (
    KrollError,
    PrescriptionError,
    RateLimitError,
    UnauthorizedError,
)
from nutramate_ui_agent.api.prescription import Prescription
from nutramate_ui_agent.api.scanner import PaperJammedError, ScannerNotFoundError
from nutramate_ui_agent.components.outputs import ProgressCircular
from nutramate_ui_agent.utils import (
    get_random_string,
    is_e2e_testing,
    listeners,
    to_ordinal,
)
from nutramate_ui_agent.utils.alert import alert
from nutramate_ui_agent.utils.constants import NOT_FOUND_URL, SIGN_IN_URL
from nutramate_ui_agent.utils.decorators import handle_error
from nutramate_ui_agent.utils.file import File
from nutramate_ui_agent.utils.themes import Color, Style

__all__ = ["Page"]

T = TypeVar("T")
P = ParamSpec("P")

logger = logging.getLogger(__name__)

ACCEPTED_FILE_TYPES = {"application/pdf", "image/jpeg", "image/png", "image/tiff"}

data_loader = solara.reactive(value=cast("Iterator[storage.Data] | None", None))
loaded_data = solara.reactive(value=cast("list[storage.Data]", []))
is_loading_finished = solara.reactive(value=False)
data_lock = Lock()

data_index = solara.reactive(value=0)
medicine_index = solara.reactive(value=0)

field_data = solara.reactive(storage.Data())
field_medicines: solara.Reactive[list[storage.Medicine]] = solara.reactive([])

is_disabled = solara.reactive(value=True)
show_overlay = solara.reactive(value=False)
overlay_progress: solara.Reactive[int | None] = solara.reactive(None)
overlay_message: solara.Reactive[str | None] = solara.reactive(None)
continue_with_error = solara.reactive(value=False)


def _handle_overlay(func: Callable[P, T]) -> Callable[P, T]:
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
        show_overlay.value = True

        try:
            return func(*args, **kwargs)
        finally:
            show_overlay.value = False
            overlay_progress.value = None
            overlay_message.value = None

    return wrapper


def _get_medicines() -> Iterable[storage.Medicine]:
    for m in field_medicines.value:
        if m.is_deleted:
            continue

        yield m


def _init(work_name: str) -> None:
    data_loader.value = iter(storage.load(work_name))

    try:
        first_data = next(data_loader.value)
    except StopIteration:
        pass
    else:
        if len(first_data.medicines) > 0:
            first_medicine = first_data.medicines[0].replace(is_seen=True)
            first_data = first_data.replace(
                medicines=[first_medicine, *first_data.medicines[1:]]
            )

        loaded_data.value = [first_data]

    data_index.value = 0
    medicine_index.value = 0

    field_data.value = (
        loaded_data.value[data_index.value]
        if len(loaded_data.value) > 0
        else storage.Data()
    )
    field_medicines.value = (
        field_data.value.medicines if len(loaded_data.value) > 0 else []
    )

    is_disabled.value = len(loaded_data.value) == 0
    show_overlay.value = False
    overlay_progress.value = None
    continue_with_error.value = False

    logger.info("Workspace has been initialized.")


def _save() -> None:
    if len(loaded_data.value) == 0:
        return

    start = time.time()

    field_data.value = field_data.value.replace(
        medicines=[*field_medicines.value],
        medicine_index=medicine_index.value,
    )

    loaded_data.value[data_index.value] = field_data.value

    try:
        field_data.value.save()
    except Exception:
        alert.error(
            f"Something went wrong while saving the prescription "
            f"'{field_data.value.title}'."
        )
        logger.exception("")
        raise
    finally:
        is_disabled.value = False

    logger.info(
        "Prescription '%s' saved in %.6f seconds.",
        field_data.value.title,
        time.time() - start,
    )


@listeners.on_home
def _reset() -> None:
    is_disabled.value = True

    _save()

    data_index.value = 0
    medicine_index.value = 0
    loaded_data.value = []
    is_loading_finished.value = False

    field_data.value = storage.Data()
    field_medicines.value = []

    show_overlay.value = False
    continue_with_error.value = False

    logger.info("Workspace has been reset.")


def _can_navigate() -> bool:
    if is_e2e_testing():
        return True

    return (
        not is_disabled.value
        and field_data.value.are_required_filled()
        and all(m.is_seen for m in _get_medicines())
    )


def _navigate(index: int) -> None:
    _save()

    if index == data_index.value:
        return

    is_disabled.value = True

    with data_lock:
        loaded_data.value[data_index.value] = field_data.value.replace(
            medicines=[*field_medicines.value],
            medicine_index=medicine_index.value,
        )
        field_data.value = loaded_data.value[index].replace(is_seen=True)

    data_index.value = index

    medicine_index.value = field_data.value.medicine_index
    field_medicines.value = field_data.value.medicines

    logger.info("Navigated to %dth data", index + 1)

    is_disabled.value = False


def _submit(index: int) -> None:
    logger.debug("Submitting data to Kroll: %s", str(field_data.value))

    _navigate(index)
    data = field_data.value

    try:
        kroll.send(data)
    except KrollError as e:
        alert.error(f"Could not send the prescription '{data.title}' to Kroll: {e}")
        raise
    except Exception:
        alert.error(
            "Something went wrong while sending the prescription "
            f"'{data.title}' to Kroll. Please try again later."
        )
        raise
    else:
        alert.success(f"Prescription '{data.title}' sent successfully!")


@components.component
def Patient() -> None:
    color = "lightyellow"

    is_patient_disabled = solara.use_memo(
        lambda: is_disabled.value,
        dependencies=[is_disabled.value],
    )

    def on_change(**changes: object) -> None:
        new_patient = field_data.value.patient.replace(**changes)
        field_data.value = field_data.value.replace(patient=new_patient)

    with (
        components.Section(color=color),
        solara.Row(
            gap=Style.gap,
            style={"background-color": "transparent", "width": "100%"},
        ),
    ):
        components.RequiredInputText(
            "Patient First Name",
            value=field_data.value.patient.first_name,
            disabled=is_patient_disabled,
            on_value=lambda value: on_change(first_name=value),
        )
        components.RequiredInputText(
            "Patient Last Name",
            value=field_data.value.patient.last_name,
            disabled=is_patient_disabled,
            on_value=lambda value: on_change(last_name=value),
        )
        components.RequiredInputText(
            "PHN",
            value=field_data.value.patient.phn,
            disabled=is_patient_disabled,
            on_value=lambda value: on_change(phn=value),
        )


@components.component
def Doctor() -> None:
    color = "pink"

    is_doctor_disabled = solara.use_memo(
        lambda: is_disabled.value,
        dependencies=[is_disabled.value],
    )

    def on_change(**changes: object) -> None:
        new_doctor = field_data.value.doctor.replace(**changes)
        field_data.value = field_data.value.replace(doctor=new_doctor)

    with (
        components.Section(color=color),
        solara.Row(gap=Style.gap, style={"background-color": "transparent"}),
    ):
        components.RequiredInputText(
            "Doctor First Name",
            value=field_data.value.doctor.first_name,
            disabled=is_doctor_disabled,
            on_value=lambda value: on_change(first_name=value),
        )
        components.RequiredInputText(
            "Doctor Last Name",
            value=field_data.value.doctor.last_name,
            disabled=is_doctor_disabled,
            on_value=lambda value: on_change(last_name=value),
        )
        # ruff: noqa: ERA001
        # components.RequiredInputText(
        #     "Doctor Phone",
        #     value=field_data.value.doctor.phone,
        #     disabled=is_doctor_disabled,
        #     on_value=lambda value: on_change(phone=value),
        # )


@components.component
def Medicines() -> None:  # noqa: C901, PLR0915
    router = solara.use_router()

    color = "lightgreen"
    row_style = {
        "background-color": "transparent",
        "align-items": "center",
    }
    font_style = {"font-size": "1.5rem"}

    @handle_error(router=router)
    def get_item() -> storage.Medicine:
        medicines = list(_get_medicines())

        medicine_index.value = min(max(0, len(medicines) - 1), medicine_index.value)

        return (
            storage.Medicine()
            if len(medicines) == 0
            else medicines[medicine_index.value]
        )

    @handle_error(router=router)
    def is_medicine_disabled() -> bool:
        return is_disabled.value or not any(_get_medicines())

    @handle_error(router=router)
    def can_navigate_medicine() -> bool:
        return not is_medicine_disabled() and get_item().are_required_filled()

    @handle_error(router=router)
    def get_total_quantity() -> int:
        if not any(_get_medicines()):
            return 0

        medicine = get_item()
        return medicine.quantity * (medicine.refills + 1)

    @handle_error(router=router)
    def update_item(**changes: object) -> None:
        new_medicines = field_medicines.value.copy()

        # Find the absolute index for all medicines
        index = medicine_index.value
        while index < len(new_medicines) - 1:
            if not new_medicines[index].is_deleted:
                break

            index += 1

        new_medicines[index] = get_item().replace(**changes)
        field_medicines.value = new_medicines
        field_data.value = field_data.value.replace(medicines=[*field_medicines.value])

    @handle_error(router=router)
    def get_navigation_disabled_reason(*, is_previous: bool) -> str | None:
        if can_navigate_medicine():
            return None

        return (
            "Fill "
            + ", ".join(
                [
                    f"'{field.title().replace('_', ' ')}'"
                    for field in get_item().get_missing_fields()
                ]
            )
            + f" before moving to the {'previous' if is_previous else 'next'} medicine"
        )

    @handle_error(router=router)
    def on_previous() -> None:
        if not any(_get_medicines()) or medicine_index.value <= 0:
            return

        _save()

        medicine_index.value -= 1

        update_item(is_seen=True)

    @handle_error(router=router)
    def on_next() -> None:
        if (
            not any(_get_medicines())
            or medicine_index.value >= len(list(_get_medicines())) - 1
        ):
            return

        _save()

        medicine_index.value += 1

        update_item(is_seen=True)

    with solara.Column(gap="0", style={"height": "100%"}):
        with components.Section(
            color=color,
            style={
                "border-radius": f"{Style.border_radius} {Style.border_radius} 0 0",
            },
        ):
            with solara.Row(justify="space-between", style=row_style):
                medicines = list(_get_medicines())

                with solara.Row(style=row_style):
                    solara.Text(
                        "Rx #"
                        + (
                            str(medicine_index.value + 1) if len(medicines) > 0 else "0"
                        ),
                        style=font_style,
                    ).meta(ref="medicine_title")

                with solara.Row(style=row_style):
                    solara.Text(
                        "Total Rx:",
                        style=font_style,
                    )

                    text = solara.Text(
                        "0" if is_disabled.value else str(len(medicines)),
                        style={
                            **font_style,
                            "background-color": "white",
                            "padding": "0 0.5rem",
                            "border": "1px solid grey",
                            "border-radius": Style.border_radius,
                        },
                    ).meta(ref="medicine_count")
                    if not is_disabled.value and any(medicines):
                        with solara.GridFixed(
                            columns=min(10, len(medicines)),
                        ) as group:
                            [
                                rv.Chip(
                                    children=[rv.Text(children=[m.name])],
                                    color="white",
                                )
                                for m in medicines
                            ]
                        solara.Tooltip(group, children=[text])

                    button = cast(
                        "components.Component",
                        solara.IconButton(
                            "mdi-minus-circle",
                            disabled=is_medicine_disabled(),
                            large=True,
                            color="error",
                            on_click=lambda: None,
                        ).meta(ref="medicine_delete_button"),
                    )

                    with (
                        solara.Tooltip("Open the menu to select a medicine to delete"),
                        solara.Column(style=row_style),
                        components.Menu(button),
                    ):
                        for i, medicine in enumerate(field_medicines.value):
                            if medicine.is_deleted:
                                continue

                            def on_delete(i: int = i) -> None:
                                new_medicines = field_medicines.value.copy()

                                new_medicines[i] = new_medicines[i].replace(
                                    is_deleted=True
                                )

                                field_data.value = field_data.value.replace(
                                    medicines=new_medicines
                                )
                                field_medicines.value = new_medicines

                                medicine_index.value = min(
                                    medicine_index.value,
                                    max(0, len(list(_get_medicines())) - 1),
                                )

                            with solara.Tooltip(f"Delete {medicine.brand_name}"):
                                solara.Button(
                                    medicine.name, on_click=on_delete, block=True
                                ).meta(ref="medicine_delete_menu_item")

                    button = cast(
                        "components.Component",
                        solara.IconButton(
                            "mdi-plus-circle",
                            disabled=is_disabled.value,
                            large=True,
                            color="info",
                            on_click=lambda: None,
                        ).meta(ref="medicine_add_button"),
                    )

                    with (
                        solara.Tooltip("Open the menu to add a new medicine"),
                        solara.Column(style=row_style),
                        components.Menu(button),
                    ):
                        for i, medicine in enumerate(
                            [
                                storage.Medicine(
                                    BrandName="New Brand Name",
                                    GenericName="New Generic Name",
                                ),
                                *field_medicines.value,
                            ]
                        ):
                            if not medicine.is_deleted:
                                continue

                            def on_add(
                                i: int = i, medicine: storage.Medicine = medicine
                            ) -> None:
                                new_medicines = field_medicines.value.copy()

                                if i == 0:
                                    new_medicines.append(
                                        medicine.replace(
                                            is_deleted=False,
                                            is_seen=len(new_medicines) == 0,
                                        )
                                    )
                                else:
                                    new_medicines[i - 1] = new_medicines[i - 1].replace(
                                        is_deleted=False
                                    )

                                field_data.value = field_data.value.replace(
                                    medicines=new_medicines
                                )
                                field_medicines.value = new_medicines

                            with solara.Tooltip(f"Add {medicine.brand_name}"):
                                solara.Button(
                                    medicine.brand_name, on_click=on_add, block=True
                                ).meta(ref="medicine_add_menu_item")

            row_style = {
                **row_style,
                "margin": "0.5rem 0 !important",
            }

            with solara.Row(gap=f"calc({Style.gap} * 2)", style=row_style):
                components.RequiredInputText(
                    "Brand Name",
                    label_right_margin="1.8rem",
                    value=get_item().brand_name,
                    disabled=is_medicine_disabled()
                    or get_item().name_type != "Brand Name",
                    outer_label=True,
                    on_value=lambda value: update_item(brand_name=value),
                ).meta(ref="medicine_brand_name_text_field")
                components.RequiredInputText(
                    "Generic Name",
                    value=get_item().generic_name,
                    disabled=is_medicine_disabled()
                    or get_item().name_type != "Generic Name",
                    outer_label=True,
                    on_value=lambda value: update_item(generic_name=value),
                ).meta(ref="medicine_generic_name_text_field")

            with solara.Row(style=row_style):
                components.Label(
                    "Search By",
                    right_margin="2.3rem",
                    disabled=is_medicine_disabled(),
                )
                components.RadioGroup(
                    values=get_item().get_name_types(),
                    on_value=lambda _, value: update_item(name_type=value),
                    disabled=is_medicine_disabled(),
                    index=get_item().get_name_types().index(get_item().name_type),
                    horizontal=True,
                ).meta(ref="medicine_search_by_radio_group")

            with solara.Row(gap=f"calc({Style.gap} * 2)", style=row_style):
                components.InputText(
                    "Strength",
                    label_right_margin="3.5rem",
                    value=get_item().strength,
                    disabled=is_medicine_disabled(),
                    outer_label=True,
                    on_value=lambda value: update_item(strength=value),
                )
                components.InputText(
                    "Form",
                    value=get_item().form,
                    disabled=is_medicine_disabled(),
                    outer_label=True,
                    on_value=lambda value: update_item(form=value),
                )

        with components.Section(
            color="lightgrey",
            fill=True,
            style={"border-radius": f"0 0 {Style.border_radius} {Style.border_radius}"},
        ):
            row_style = {
                **row_style,
                "margin": "0 !important",
                "background-color": "transparent",
            }
            with solara.Row(
                gap=Style.gap,
                style=row_style,
            ):
                components.RequiredInputText(
                    "Sig",
                    label_right_margin="5rem",
                    value=get_item().sig_instruction,
                    disabled=is_medicine_disabled(),
                    outer_label=True,
                    on_value=lambda value: update_item(sig_instruction=value),
                )

            with solara.Row(
                gap=Style.gap,
                style=row_style,
            ):
                components.InputInt(
                    "Disp Qty",
                    label_right_margin="3.2rem",
                    value=get_item().quantity,
                    disabled=is_medicine_disabled(),
                    outer_label=True,
                    on_value=lambda value: update_item(quantity=value),
                ).meta(ref="medicine_quantity_text_field")
                solara.Text("+", style=font_style)
                components.InputInt(
                    "Refills",
                    value=get_item().refills,
                    disabled=is_medicine_disabled(),
                    outer_label=True,
                    on_value=lambda value: update_item(refills=value),
                ).meta(ref="medicine_refills_text_field")
                solara.Text("=", style=font_style)
                components.InputInt(
                    "Auth Qty",
                    value=get_total_quantity(),
                    disabled=is_medicine_disabled(),
                    outer_label=True,
                    on_value=lambda _: None,
                ).meta(ref="medicine_total_quantity_text_field")

            with solara.Row(
                gap=f"calc({Style.gap} * 2)",
                justify="space-between",
                style=row_style,
            ):
                components.InputInt(
                    "Days",
                    label_right_margin="4.5rem",
                    value=get_item().days,
                    disabled=is_medicine_disabled(),
                    outer_label=True,
                    on_value=lambda value: update_item(days=value),
                )
                components.InputText(
                    "Route",
                    value=get_item().route,
                    disabled=is_medicine_disabled(),
                    outer_label=True,
                    on_value=lambda value: update_item(route=value),
                )
                components.Select(
                    "Rx Status",
                    index=storage.Medicine.get_status_options().index(
                        get_item().status
                    ),
                    values=storage.Medicine.get_status_options(),
                    disabled=is_medicine_disabled(),
                    outer_label=True,
                    on_value=lambda _, value: update_item(status=value),
                    dense=True,
                    background_color="white",
                )

            with solara.Row(gap=Style.gap, style=row_style):
                with solara.Row(gap="0", style={**row_style, "width": "100%"}):
                    components.Label(
                        "Additional Action",
                        disabled=is_medicine_disabled(),
                    )
                    components.InputText(
                        None,
                        value=get_item().additional_action,
                        disabled=True,
                    )

                @handle_error(router=router)
                def on_special_case(*, is_special_case: bool) -> None:
                    if not is_special_case:
                        update_item(dispense_in_pack_size=False)

                    update_item(is_special_case=is_special_case)

                components.Checkbox(
                    label="Special Case",
                    value=get_item().is_special_case,
                    disabled=is_medicine_disabled(),
                    on_value=lambda value: on_special_case(is_special_case=value),
                ).meta(ref="medicine_special_case_checkbox")

                if get_item().is_special_case:
                    components.Checkbox(
                        label="Dispense in Pack Size",
                        disabled=is_medicine_disabled(),
                        value=get_item().is_special_case
                        and get_item().dispense_in_pack_size,
                        on_value=lambda value: update_item(dispense_in_pack_size=value),
                    ).meta(ref="medicine_dispense_in_pack_size_checkbox")

            row_style.pop("margin")

            with solara.Row(justify="space-between", style=row_style):
                button = cast(
                    "components.Component",
                    solara.Button(
                        "Previous",
                        disabled=not can_navigate_medicine()
                        or medicine_index.value == 0,
                        on_click=on_previous,
                        style={"pointer-events": "auto"},
                    ).meta(ref="medicine_prev_button"),
                )

                if not is_medicine_disabled() and medicine_index.value > 0:
                    solara.Tooltip(
                        get_navigation_disabled_reason(is_previous=True)
                        or "Move to the previous medicine",
                        [button],
                    )

                medicines = list(_get_medicines())

                rv.ProgressLinear(
                    value=(medicine_index.value + 1) / len(medicines) * 100
                    if len(medicines) > 0
                    else 0,
                    rounded=True,
                    height=10,
                    color=Color.primary,
                )

                solara.Text(
                    "0/0"
                    if not any(_get_medicines())
                    else (f"{medicine_index.value + 1}/{len(list(_get_medicines()))}"),
                    style={
                        "font-weight": "bold",
                        "font-size": "1.5rem",
                    },
                ).meta(ref="medicine_page_text")

                button = cast(
                    "components.Component",
                    solara.Button(
                        "Next",
                        disabled=not can_navigate_medicine()
                        or not medicine_index.value < len(list(_get_medicines())) - 1,
                        on_click=on_next,
                        color=Color.primary,
                        style={
                            "color": "white",
                            # Show the tooltip even if the button is disabled
                            "pointer-events": "auto",
                        },
                    ).meta(ref="medicine_next_button"),
                )

                if (
                    not is_medicine_disabled()
                    and medicine_index.value < len(list(_get_medicines())) - 1
                ):
                    solara.Tooltip(
                        get_navigation_disabled_reason(is_previous=False)
                        or "Move to the next medicine",
                        children=[button],
                    )


@components.component
def PrescriptionSelector() -> None:  # noqa: C901
    def get_navigation_disabled_reason() -> str | None:
        if _can_navigate():
            return None

        if not field_data.value.are_required_filled():
            return (
                "Fill "
                + ", ".join(
                    [
                        f"'{f.title().replace('_', ' ')}'"
                        for f in (field_data.value.get_missing_fields())
                    ]
                )
                + " before moving to a different prescription"
            )
        if not all(m.is_seen for m in _get_medicines()):
            return "Check all medicines before moving to a different prescription"

        return None

    disabled_reason = get_navigation_disabled_reason()

    with solara.Row(
        style={
            "background-color": "transparent",
            "width": "100%",
            "align-items": "center",
        }
    ):
        with (
            solara.Tooltip(disabled_reason or "Move to the previous prescription"),
            solara.Column(),
        ):
            solara.Button(
                "Previous",
                disabled=data_index.value <= 0 or disabled_reason is not None,
                on_click=lambda: _navigate(max(0, data_index.value - 1)),
            )

        if field_data.value.is_sent_successfully:
            bg_color = "#90EE90"  # light green
        elif field_data.value.is_sent_unsuccessfully:
            bg_color = "#F08080"  # light coral
        elif field_data.value.is_seen:
            bg_color = "white"
        else:
            bg_color = "#FFFFE0"  # light yellow

        with solara.Column(style={"width": "100%"}):
            data_list = list(loaded_data.value)

            if len(data_list) > 0:
                data_list[data_index.value] = field_data.value

            values = [
                field_data.value.title if i == data_index.value else d.title
                for i, d in enumerate(loaded_data.value)
            ]

            for i, d in enumerate(data_list):
                if d.is_sent_successfully:
                    values[i] = f"🟢 {values[i]}"
                elif d.is_sent_unsuccessfully:
                    values[i] = f"🔴 {values[i]}"
                elif d.is_seen:
                    values[i] = f"⚪️ {values[i]}"
                else:
                    values[i] = f"🟡️ {values[i]}"

            components.Select(
                label="Prescription",
                disabled=disabled_reason is not None,
                index=data_index.value,
                values=values,
                on_value=lambda index, _: _navigate(index),
                background_color=bg_color,
            )
        with (
            solara.Tooltip(disabled_reason or "Move to the next prescription"),
            solara.Row(style={"background-color": "transparent"}),
        ):
            if not is_loading_finished.value:
                ProgressCircular(size=None, width=None)

            solara.Button(
                "Next",
                disabled=(
                    data_index.value >= len(loaded_data.value) - 1
                    or disabled_reason is not None
                ),
                on_click=lambda: _navigate(
                    min(len(loaded_data.value) - 1, data_index.value + 1)
                ),
            )


@components.component
def Viewer(*, work_name: str) -> None:  # noqa: C901, PLR0915
    router = solara.use_router()

    color = "lightblue"

    @handle_error(router=router)
    @_handle_overlay
    def on_file(files_list: list[File]) -> None:
        start = time.time()
        files = set(files_list)
        removed: set[File] = set()

        for file in files:
            if file.type_ in ACCEPTED_FILE_TYPES:
                continue

            removed.add(file)
            alert.warning(f"Ignored unsupported file: {file.name}")

        if len(files) == len(removed):
            return

        data = extract_files(files)

        if len(data) == 0:
            return

        loaded_data.value = data

        data_index.value = 0
        field_data.value = loaded_data.value[data_index.value]
        medicine_index.value = field_data.value.medicine_index
        field_medicines.value = field_data.value.medicines

        end = time.time()

        logger.info(
            "Uploaded %d prescriptions in %.6f seconds.",
            len(data),
            end - start,
        )

    @handle_error(router=router)
    def extract(file: File, *, overwrite: bool = False) -> Prescription | None:
        start = time.time()
        try:
            p = prescription.extract(file, work_name=work_name, overwrite=overwrite)
        except UnauthorizedError:
            Token().logout()
            alert.error("Your login session has expired. Please sign in again.")
            router.push(SIGN_IN_URL)
        except RateLimitError:
            alert.error(
                "You have reached your daily limit for the "
                f"prescription '{file.name}'. "
                "Please try again tomorrow."
            )
        except PrescriptionError as e:
            alert.error(f"Failed to extract the prescription '{file.name}': {e}")
        except Exception:
            alert.error(f"Something went wrong for the prescription '{file.name}'. ")
            logger.exception("")
        else:
            end = time.time()

            logger.info(
                "Extracted the prescription '%s' in %.6f seconds.",
                file.name,
                end - start,
            )

            return p

        return None

    @handle_error(router=router)
    @_handle_overlay
    def extract_files(
        files: Iterable[File],
        *,
        overwrite: bool = False,
    ) -> list[storage.Data]:
        files_list = list(files)

        overlay_progress.value = 1
        overlay_message.value = "Extracting prescriptions..."

        prescriptions: list[Prescription] = []

        for i, file in enumerate(files):
            p = extract(file, overwrite=overwrite)

            if p is None:
                p = prescription.get_empty(file, work_name=work_name)

            prescriptions.append(p)

            overlay_progress.value = int((i + 1) / len(files_list) * 100)

        overlay_progress.value = 100

        data: list[storage.Data] = []
        for i, p in enumerate(prescriptions):
            data.append(p.to_data(work_name=work_name).replace(is_seen=i == 0).save())

        is_disabled.value = len(data) + len(loaded_data.value) == 0

        is_loading_finished.value = True

        return data

    @handle_error(router=router)
    @_handle_overlay
    def scan() -> None:
        old_work = loaded_data.value

        overlay_message.value = "Scanning the 1st document..."

        try:
            for i, doc in enumerate(scanner.scan()):
                start = time.time()
                data_name = f"scanned_{get_random_string(5)}.jpg"
                doc_data = doc.data()

                doc.save(storage.get_scanned_storage_path() / data_name)

                file = File(
                    name=data_name,
                    size=len(doc_data),
                    type_="image/jpeg",
                    data=doc_data,
                )

                overlay_message.value = (
                    "Extracting the prescription from the "
                    f"{to_ordinal(i + 1)} document..."
                )

                p = extract(file)

                if p is None:
                    p = prescription.get_empty(file, work_name=work_name)

                overlay_message.value = (
                    f"Saving the {to_ordinal(i + 1)} prescription..."
                )

                loaded_data.value = [
                    *loaded_data.value,
                    p.to_data(work_name=work_name).replace(is_seen=i == 0).save(),
                ]

                overlay_message.value = f"Scanning the {to_ordinal(i + 2)} document..."
                end = time.time()

                logger.info(
                    "Scanned the document '%s' in %.6f seconds.",
                    file.name,
                    end - start,
                )
        except ScannerNotFoundError:
            alert.error("Could not find a connected scanner.")
            return
        except PaperJammedError:
            alert.error(
                "The paper in the scanner is jammed. "
                "Please clean it before trying again."
            )
        except Exception:
            alert.error("Something went wrong while scanning prescriptions.")
            logger.exception("")
            return

        num_scanned = len(loaded_data.value) - len(old_work)

        if num_scanned == 0:
            return

        alert.success(f"Scanned {num_scanned} prescription(s) from the scanner.")

        if len(old_work) == 0:
            _init(work_name)
            return

        _navigate(len(old_work))

    @handle_error(router=router)
    @_handle_overlay
    def re_extract() -> None:
        start = time.time()

        _save()

        logger.info("Re-extracting the prescription...")

        data = extract_files([field_data.value.prescription_file], overwrite=True)

        loaded_data.value[data_index.value] = data[0]
        field_data.value = loaded_data.value[data_index.value]
        medicine_index.value = 0
        field_medicines.value = field_data.value.medicines

        end = time.time()
        logger.info("Re-extracted the prescription in %.6f seconds.", end - start)

    @handle_error(router=router)
    def re_extract_all() -> None:
        start = time.time()

        _save()

        logger.info("Re-extracting all prescriptions...")

        loaded_data.value = extract_files(
            [d.prescription_file for d in loaded_data.value],
            overwrite=True,
        )

        data_index.value = 0
        field_data.value = loaded_data.value[data_index.value]
        medicine_index.value = 0
        field_medicines.value = field_data.value.medicines

        end = time.time()
        logger.info("Re-extracted all prescriptions in %.6f seconds.", end - start)

    @handle_error(router=router)
    def delete() -> None:
        data = field_data.value

        if len(loaded_data.value) == 1:
            _reset()
            data.delete()
            return

        new_work = [d for i, d in enumerate(loaded_data.value) if i != data_index.value]

        if len(new_work) == data_index.value:
            data_index.value -= 1

        new_work[data_index.value] = new_work[data_index.value].replace(is_seen=True)

        field_data.value = new_work[data_index.value]
        medicine_index.value = field_data.value.medicine_index
        field_medicines.value = field_data.value.medicines

        loaded_data.value = new_work

        data.delete()

    @handle_error(router=router)
    def delete_all() -> None:
        old_work = loaded_data.value
        _reset()
        for d in old_work:
            d.delete()

    with components.Section(color=color, fill=True):
        if field_data.value.corrected_prescription_file.size == 0:
            components.FileDrop(file_types=ACCEPTED_FILE_TYPES, on_change=on_file)
            with solara.Tooltip("Scan prescriptions from the connected scanner"):
                solara.Button("Scan Prescriptions", on_click=scan).meta(
                    ref="viewer_scan_button"
                )
            return

        with solara.Row(
            justify="space-between",
            style={
                "background-color": "transparent",
                "padding-bottom": Style.gap,
                "align-items": "center",
            },
        ):
            PrescriptionSelector()

        components.PDFViewer(
            field_data.value.corrected_prescription_file,
            style={
                "width": "100%",
                "height": "100%",
                "border-radius": Style.border_radius,
            },
        )

        with solara.Row(
            justify="space-between",
            style={
                "background-color": "transparent",
                "padding-top": Style.gap,
                "align-items": "center",
            },
        ):

            @handle_error(router=router)
            def on_more(files: list[File]) -> None:
                start = time.time()

                _save()

                old_work = loaded_data.value

                data = extract_files(files)
                if len(data) == 0:
                    return

                loaded_data.value = [*old_work, *data]

                data_index.value = len(old_work)
                field_data.value = loaded_data.value[data_index.value]
                medicine_index.value = 0
                field_medicines.value = field_data.value.medicines

                alert.success(f"Added {len(data)} more prescription(s).")

                _navigate(len(old_work))

                end = time.time()

                logger.info(
                    "Uploaded %d more prescriptions in %.6f seconds",
                    len(data),
                    end - start,
                )

            with (
                solara.Tooltip(
                    "Open the menu to add more prescriptions to this workspace"
                ),
                solara.Column(),
            ):
                activator = cast(
                    "components.Component",
                    solara.Button("Add More", disabled=is_disabled.value),
                )
                with components.Menu(activator):
                    with (
                        solara.Tooltip("Select files to upload"),
                        solara.Column(),
                        components.FileUpload(
                            file_types=ACCEPTED_FILE_TYPES,
                            on_change=on_more,
                        ),
                    ):
                        solara.Button("Select Files", block=True).meta(
                            ref="viewer_more_files_button"
                        )

                    with solara.Tooltip(
                        "Scan prescriptions from the connected scanner"
                    ):
                        solara.Button(
                            "Scan Prescriptions", on_click=scan, block=True
                        ).meta(ref="viewer_more_scan_button")

            if len(loaded_data.value) > 1:
                with solara.Tooltip(
                    "Continue to send the next prescription to the Kroll "
                    "even if the previous one failed"
                ):
                    components.Checkbox(
                        "Continue When Failed",
                        disabled=is_disabled.value,
                        value=continue_with_error.value,
                        on_value=lambda value: continue_with_error.set(value),
                    ).meta(ref="viewer_continue_with_error_checkbox")
            with solara.Row(style={"background-color": "transparent"}):
                with (
                    solara.Tooltip(
                        "Open the menu to re-extract the "
                        "prescription from this workspace"
                    ),
                    solara.Column(),
                ):
                    activator = cast(
                        "components.Component",
                        solara.Button(
                            "Re-extract",
                            disabled=is_disabled.value,
                            color="success",
                        ),
                    )

                    with components.Menu(activator):
                        with solara.Tooltip(
                            "Re-extract the prescription "
                            f"'{field_data.value.title}' "
                            "from this workspace"
                        ):
                            solara.Button(
                                field_data.value.title,
                                on_click=re_extract,
                                block=True,
                            ).meta(ref="viewer_re_extract_button")
                        if len(loaded_data.value) > 1:
                            with solara.Tooltip(
                                "Re-extract all prescriptions from this workspace"
                            ):
                                solara.Button(
                                    "All",
                                    on_click=re_extract_all,
                                    block=True,
                                ).meta(ref="viewer_re_extract_all_button")

                activator = cast(
                    "components.Component",
                    solara.Button(
                        "Delete",
                        disabled=is_disabled.value,
                        color="error",
                    ),
                )

                with (
                    solara.Tooltip(
                        "Open the menu to delete the prescription from this workspace"
                    ),
                    solara.Column(),
                    components.Menu(activator),
                ):
                    with solara.Tooltip(
                        f"Delete the prescription '{field_data.value.title}' "
                        "from this workspace"
                    ):
                        solara.Button(
                            field_data.value.title,
                            on_click=delete,
                            block=True,
                        ).meta(ref="viewer_delete_button")
                    if len(loaded_data.value) > 1:
                        with solara.Tooltip(
                            "Delete all prescriptions from this workspace"
                        ):
                            solara.Button(
                                "All",
                                on_click=delete_all,
                                block=True,
                            ).meta(ref="viewer_delete_all_button")


@components.component
def Controller() -> None:  # noqa: C901, PLR0915
    router = solara.use_router()

    is_submit_multiple_enabled = solara.use_memo(
        lambda: len(loaded_data.value) > 1,
        dependencies=[loaded_data.value],
    )

    color = "lightblue"
    row_style = {"background-color": "transparent", "align-items": "center"}

    @handle_error(router=router)
    @_handle_overlay
    def submit() -> None:
        try:
            _submit(data_index.value)
        except Exception:
            logger.exception(msg="")

    @handle_error(router=router)
    @_handle_overlay
    def submit_all() -> None:
        for i in range(len(loaded_data.value)):
            try:
                _submit(i)
            except Exception:
                logger.exception("")

                if not continue_with_error.value:
                    break

    @handle_error(router=router)
    @_handle_overlay
    def submit_not_sent() -> None:
        for i, data in enumerate(loaded_data.value):
            if data.is_sent:
                continue

            try:
                _submit(i)
            except Exception:
                logger.exception("")

                if not continue_with_error.value:
                    break

    @handle_error(router=router)
    @_handle_overlay
    def submit_failed() -> None:
        for i, data in enumerate(loaded_data.value):
            if not data.is_sent_unsuccessfully:
                continue

            try:
                _submit(i)
            except Exception:
                logger.exception("")

                if not continue_with_error.value:
                    break

    @handle_error(router=router)
    def update(**changes: object) -> None:
        field_data.value = field_data.value.replace(**changes)
        loaded_data.value[data_index.value] = field_data.value

    @handle_error(router=router)
    def update_adjudication_decision(value: str) -> None:
        field_data.value = field_data.value.replace(adjudication_decision=value)

        for i, data in enumerate(loaded_data.value):
            loaded_data.value[i] = data.replace(adjudication_decision=value)

    @handle_error(router=router)
    def get_submit_disabled_reason(
        data: storage.Data, medicines: Sequence[storage.Medicine]
    ) -> str | None:
        if is_e2e_testing():
            return None

        if not data.is_seen:
            return f"Check the prescription '{data.title}' before sending to Kroll"
        if not data.are_required_filled():
            return (
                "Fill "
                + ", ".join(
                    [
                        f"'{field.title().replace('_', ' ')}'"
                        for field in data.get_missing_fields()
                    ]
                )
                + " for the prescription "
                + f"'{data.title}' before sending to Kroll"
            )
        if not all(m.is_seen for m in medicines):
            return (
                "Check all medicines for the prescription "
                f"'{data.title}' before sending to Kroll"
            )

        return None

    with (
        components.Section(color=color),
        solara.Row(justify="space-between", style=row_style),
    ):
        components.RadioGroup(
            values=field_data.value.get_adjudication_decision_options(),
            on_value=lambda _, value: update_adjudication_decision(value),
            index=field_data.value.get_adjudication_decision_options().index(
                field_data.value.adjudication_decision
            ),
            horizontal=True,
            disabled=is_disabled.value,
        ).meta(ref="controller_radio_group")

        with solara.Row(style=row_style):
            with solara.Tooltip(
                "Ignore the previous progress of sending the "
                f"prescription '{field_data.value.title}' "
                "to Kroll and start over from the beginning"
            ):
                components.Checkbox(
                    "Start Over",
                    value=field_data.value.start_over,
                    disabled=is_disabled.value,
                    on_value=lambda value: update(start_over=value),
                    style={"white-space": "nowrap"},
                )

            submit_disabled_reason = get_submit_disabled_reason(
                field_data.value, field_medicines.value
            )

            submit_all_disabled_reason: str | None = None
            submit_not_sent_disabled_reason: str | None = (
                None
                if any(not d.is_sent for d in loaded_data.value)
                else "There are no prescriptions that are not processed"
            )
            submit_failed_disabled_reason: str | None = (
                None
                if any(d.is_sent_unsuccessfully for d in loaded_data.value)
                else "There are no prescriptions that are failed to send to Kroll"
            )

            for i, d in enumerate(loaded_data.value):
                data = field_data.value if i == data_index.value else d
                medicines = (
                    field_medicines.value if i == data_index.value else d.medicines
                )
                if submit_all_disabled_reason is None:
                    submit_all_disabled_reason = get_submit_disabled_reason(
                        data, medicines
                    )

                if submit_not_sent_disabled_reason is None and not d.is_sent:
                    submit_not_sent_disabled_reason = get_submit_disabled_reason(
                        data, medicines
                    )

                if submit_failed_disabled_reason is None and d.is_sent_unsuccessfully:
                    submit_failed_disabled_reason = get_submit_disabled_reason(
                        data, medicines
                    )

            button = cast(
                "components.Component",
                solara.Button(
                    "Submit",
                    on_click=submit,
                    disabled=is_disabled.value or submit_disabled_reason is not None,
                    color=Color.primary,
                    style={"color": "white", "pointer-events": "auto"},
                ).meta(ref="controller_submit_button"),
            )

            solara.Tooltip(
                submit_disabled_reason
                or f"Send prescription '{field_data.value.title}' to Kroll",
                children=[] if is_disabled.value else [button],
            )

            if not is_submit_multiple_enabled:
                return

            activator = cast(
                "components.Component",
                solara.Button(
                    "Submit Multiple",
                    disabled=is_disabled.value,
                    color=Color.primary,
                    style={"color": "white", "pointer-events": "auto"},
                ),
            )
            with components.Menu(activator=activator):
                with solara.Tooltip(
                    submit_not_sent_disabled_reason
                    or "Send prescription(s) that are not processed yet to Kroll"
                ):
                    solara.Button(
                        "Not Processed",
                        disabled=submit_not_sent_disabled_reason is not None,
                        on_click=submit_not_sent,
                        block=True,
                        style={"pointer-events": "auto"},
                    ).meta(ref="controller_submit_not_sent_button")

                with solara.Tooltip(
                    submit_failed_disabled_reason
                    or ("Send prescription(s) that were not sent successfully to Kroll")
                ):
                    solara.Button(
                        "Failed",
                        disabled=submit_failed_disabled_reason is not None,
                        on_click=submit_failed,
                        block=True,
                        style={"pointer-events": "auto"},
                    ).meta(ref="controller_submit_failed_button")

                with solara.Tooltip(
                    submit_all_disabled_reason or "Send all prescriptions to Kroll"
                ):
                    solara.Button(
                        "All",
                        disabled=submit_all_disabled_reason is not None,
                        on_click=submit_all,
                        block=True,
                        style={"pointer-events": "auto"},
                    ).meta(ref="controller_submit_all_button")


@components.page()
def Page(work_name: str) -> None:
    """Work page."""
    router = solara.use_router()

    @solara.lab.task
    @handle_error(router=router)
    def load_data() -> None:
        if data_loader.value is None:
            raise RuntimeError("Data loader is not initialized.")

        for data in data_loader.value:
            with data_lock:
                loaded_data.value = [*loaded_data.value, data]

        is_loading_finished.value = True

    @handle_error(router=router)
    @_handle_overlay
    def init() -> None:
        overlay_message.value = "Loading the prescriptions..."
        if not storage.has(work_name):
            router.push(NOT_FOUND_URL)
            return

        _init(work_name)

        logger.info("Workspace has been initialized.")

        load_data()

    solara.use_effect(init, [])

    with solara.Row(
        gap=Style.gap,
        style={
            "width": "100%",
            "height": "100%",
        },
    ):
        if show_overlay.value:
            components.ProgressOverlay(
                progress=overlay_progress.value,
                message=overlay_message.value,
            )
            return

        with solara.Column(
            gap=Style.gap,
            style={
                "width": "100%",
            },
        ):
            Viewer(work_name=work_name).meta(ref="viewer")

        with solara.Column(
            gap=Style.gap,
            style={
                "width": "100%",
            },
        ):
            Patient().meta(ref="patient")
            Doctor().meta(ref="doctor")
            Medicines().meta(ref="medicines")
            Controller().meta(ref="controller")
