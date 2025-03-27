"""Page to update and send the prescriptions to Kroll."""

import logging
from collections.abc import Callable, Iterable, Sequence
from typing import TypeVar

import solara
import solara.lab
from reacton import ipyvuetify as rv

from nutramate_ui_agent import components
from nutramate_ui_agent.api import kroll, prescription, storage
from nutramate_ui_agent.api.exceptions import (
    KrollError,
    PrescriptionError,
    RateLimitError,
)
from nutramate_ui_agent.utils import File, alert, listeners, platform
from nutramate_ui_agent.utils.constants import ERROR_URL, NOT_FOUND_URL
from nutramate_ui_agent.utils.themes import Color, Style

__all__ = ["Page"]

T = TypeVar("T")

logger = logging.getLogger(__name__)

ACCEPTED_FILE_TYPES = {"application/pdf", "image/jpeg", "image/png", "image/tiff"}

work = solara.reactive(storage.Work("", data=[]))
data_index = solara.reactive(value=0)
medicine_index = solara.reactive(value=0)

field_data = solara.reactive(storage.Data())
field_medicines: solara.Reactive[list[storage.Medicine]] = solara.reactive([])

is_disabled = solara.reactive(value=True)
is_submitting = solara.reactive(value=False)
continue_with_error = solara.reactive(value=False)


def _get_medicines() -> Iterable[storage.Medicine]:
    for m in field_medicines.value:
        if m.is_deleted:
            continue

        yield m


def _init(work_name: str) -> None:
    loaded_work = storage.load(work_name)
    if len(loaded_work) > 0:
        first_data = loaded_work[0].replace(is_seen=True)
        loaded_work[0] = first_data

        for i, d in enumerate(loaded_work.data):
            if len(d.medicines) == 0:
                continue

            first_medicine = d.medicines[0].replace(is_seen=True)
            new_d = d.replace(medicines=[first_medicine, *d.medicines[1:]])
            loaded_work[i] = new_d

    work.value = loaded_work

    field_data.value = work.value[0] if len(work.value) > 0 else storage.Data()
    field_medicines.value = field_data.value.medicines if len(work.value) > 0 else []
    is_disabled.value = len(work.value) == 0

    logger.info("Workspace has been initialized.")


def _save() -> None:
    field_data.value = field_data.value.replace(
        medicines=[*field_medicines.value],
        medicine_index=medicine_index.value,
    )

    work.value[data_index.value] = field_data.value

    try:
        field_data.value.save()
    except Exception:
        alert.error(
            f"Something went wrong while saving the prescription "
            f"'{field_data.value.title}'."
        )
        logger.exception("")
        raise


def _save_all() -> None:
    try:
        if len(work.value) > 0:
            _save()

        work.value.save()
    except Exception:
        alert.error(f"Something went wrong while saving the work '{work.value.name}'.")
        logger.exception("")
        raise


@listeners.on_home
def _reset() -> None:
    _save_all()

    data_index.value = 0
    medicine_index.value = 0
    work.value = storage.Work("", data=[])

    field_data.value = storage.Data()
    field_medicines.value = []

    is_disabled.value = True
    is_submitting.value = False
    continue_with_error.value = False

    logger.info("Workspace has been reset.")


def _can_navigate() -> bool:
    return (
        not is_disabled.value
        and field_data.value.are_required_filled()
        and all(m.is_seen for m in _get_medicines())
    )


def _navigate(index: int) -> None:
    if index == data_index.value:
        return

    work.value[data_index.value] = field_data.value.replace(
        medicines=[*field_medicines.value],
        medicine_index=medicine_index.value,
    )

    data_index.value = index
    work.value[data_index.value] = work.value[data_index.value].replace(is_seen=True)
    field_data.value = work.value[data_index.value]

    medicine_index.value = field_data.value.medicine_index
    field_medicines.value = field_data.value.medicines

    _save_all()


def _submit(index: int) -> None:
    _save_all()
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
def Page(work_name: str) -> None:  # noqa: C901, PLR0915
    """Work page."""
    router = solara.use_router()

    def handle_error(func: Callable[..., T]) -> Callable[..., T]:
        def wrapper(*args: object, **kwargs: object) -> T:
            try:
                return func(*args, **kwargs)
            except Exception:
                logger.exception("")
                router.push(ERROR_URL)

                # this will not be reached because of router.push
                return None  # type: ignore[return-value]

        return wrapper

    @handle_error
    def init() -> None:
        if not storage.has(work_name):
            router.push(NOT_FOUND_URL)
            return

        _init(work_name)

    solara.use_effect(init, [])

    @components.component
    def Patient() -> None:
        color = "lightyellow"

        is_patient_disabled = is_disabled.value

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

        is_doctor_disabled = is_disabled.value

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
            components.RequiredInputText(
                "Doctor Phone",
                value=field_data.value.doctor.phone,
                disabled=is_doctor_disabled,
                on_value=lambda value: on_change(phone=value),
            )

    @components.component
    def Medicines() -> None:  # noqa: C901, PLR0915
        color = "lightgreen"
        row_style = {
            "background-color": "transparent",
            "align-items": "center",
        }
        font_style = {"font-size": "1.5rem"}

        def get_item() -> storage.Medicine:
            medicines = list(_get_medicines())

            medicine_index.value = min(max(0, len(medicines) - 1), medicine_index.value)

            return (
                storage.Medicine()
                if len(medicines) == 0
                else medicines[medicine_index.value]
            )

        def is_medicine_disabled() -> bool:
            return is_disabled.value or not any(_get_medicines())

        can_go_next_medicine = solara.use_reactive(
            False if is_disabled.value else get_item().are_required_filled()
        )

        def calculate_total_quantity(medicine: storage.Medicine) -> int:
            return medicine.quantity * (medicine.refills + 1)

        total_quantity = solara.use_reactive(
            0 if not any(_get_medicines()) else calculate_total_quantity(get_item())
        )

        def update() -> None:
            total_quantity.value = calculate_total_quantity(get_item())
            can_go_next_medicine.value = (
                not is_disabled.value and get_item().are_required_filled()
            )

        def update_item(**changes: object) -> None:
            new_medicines = field_medicines.value.copy()

            new_medicines[medicine_index.value] = get_item().replace(**changes)
            field_medicines.value = new_medicines
            field_data.value = field_data.value.replace(
                medicines=[*field_medicines.value]
            )

            update()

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
                                str(medicine_index.value + 1)
                                if len(medicines) > 0
                                else "0"
                            ),
                            style=font_style,
                        )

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
                        )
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

                        button = solara.IconButton(
                            "mdi-minus-circle",
                            disabled=is_medicine_disabled(),
                            large=True,
                            color="error",
                            on_click=lambda: None,
                        )

                        with (
                            solara.Tooltip(
                                "Open the menu to select a medicine to delete"
                            ),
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

                                    _save()
                                    update()

                                with solara.Tooltip(f"Delete {medicine.name}"):
                                    solara.Button(
                                        medicine.name, on_click=on_delete, block=True
                                    )

                        button = solara.IconButton(
                            "mdi-plus-circle",
                            disabled=is_disabled.value,
                            large=True,
                            color="info",
                            on_click=lambda: None,
                        )

                        with (
                            solara.Tooltip("Open the menu to add a new medicine"),
                            solara.Column(style=row_style),
                            components.Menu(button),
                        ):
                            for i, medicine in enumerate(
                                [
                                    storage.Medicine(name="New", is_deleted=True),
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
                                        new_medicines[i - 1] = new_medicines[
                                            i - 1
                                        ].replace(is_deleted=False)

                                    field_data.value = field_data.value.replace(
                                        medicines=new_medicines
                                    )
                                    field_medicines.value = new_medicines

                                    _save()
                                    update()

                                with solara.Tooltip(f"Add {medicine.name}"):
                                    solara.Button(
                                        medicine.name, on_click=on_add, block=True
                                    )

                row_style = {
                    **row_style,
                    "margin": "0.5rem 0 !important",
                }

                with solara.Row(
                    style=row_style,
                ):
                    components.RequiredInputText(
                        "Name",
                        label_right_margin="1.3rem",
                        value=get_item().name,
                        disabled=is_medicine_disabled(),
                        outer_label=True,
                        on_value=lambda value: update_item(name=value),
                    )

                with solara.Row(gap=f"calc({Style.gap} * 2)", style=row_style):
                    components.InputText(
                        "Strength",
                        label_right_margin="0.8rem",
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
                style={
                    "border-radius": f"0 0 {Style.border_radius} {Style.border_radius}"
                },
            ):
                row_style = {
                    **row_style,
                    "background-color": "transparent",
                }
                with solara.Row(
                    gap=Style.gap,
                    style=row_style,
                ):
                    components.RequiredInputText(
                        "Sig",
                        label_right_margin="2.4rem",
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
                        value=get_item().quantity,
                        disabled=is_medicine_disabled(),
                        outer_label=True,
                        on_value=lambda value: update_item(quantity=value),
                    )
                    solara.Text("+", style=font_style)
                    components.InputInt(
                        "Refills",
                        value=get_item().refills,
                        disabled=is_medicine_disabled(),
                        outer_label=True,
                        on_value=lambda value: update_item(refills=value),
                    )
                    solara.Text("=", style=font_style)
                    components.InputInt(
                        "Auth Qty",
                        value=total_quantity.value,
                        disabled=is_medicine_disabled(),
                        outer_label=True,
                        on_value=lambda *_: None,
                    )

                with solara.Row(
                    gap=f"calc({Style.gap} * 2)",
                    justify="space-between",
                    style=row_style,
                ):
                    components.InputInt(
                        "Days",
                        label_right_margin="1.7rem",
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

                    def on_special_case(*, is_special_case: bool) -> None:
                        if not is_special_case:
                            update_item(dispense_in_pack_size=False)

                        update_item(is_special_case=is_special_case)

                    components.Checkbox(
                        label="Special Case",
                        value=get_item().is_special_case,
                        disabled=is_medicine_disabled(),
                        on_value=lambda value: on_special_case(is_special_case=value),
                    )

                    if get_item().is_special_case:
                        components.Checkbox(
                            label="Dispense in Pack Size",
                            disabled=is_medicine_disabled(),
                            value=get_item().is_special_case
                            and get_item().dispense_in_pack_size,
                            on_value=lambda value: update_item(
                                dispense_in_pack_size=value
                            ),
                        )

                row_style.pop("margin")

                with solara.Row(justify="space-between", style=row_style):

                    def on_previous() -> None:
                        if medicine_index.value <= 0:
                            return

                        medicine_index.value -= 1

                        _save()
                        update_item(is_seen=True)

                    def on_next() -> None:
                        if (
                            not any(_get_medicines())
                            and medicine_index.value >= len(list(_get_medicines())) - 1
                        ):
                            return

                        medicine_index.value += 1

                        _save()
                        update_item(is_seen=True)

                    with solara.Tooltip("Move to the previous medicine"):
                        solara.Button(
                            "Previous",
                            disabled=is_disabled.value
                            or not any(_get_medicines())
                            or medicine_index.value == 0,
                            on_click=on_previous,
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
                        else (
                            f"{medicine_index.value + 1}/{len(list(_get_medicines()))}"
                        ),
                        style={
                            "font-weight": "bold",
                            "font-size": "1.5rem",
                        },
                    )

                    button = solara.Button(
                        "Next",
                        disabled=is_disabled.value
                        or not any(_get_medicines())
                        or not can_go_next_medicine.value
                        or not medicine_index.value < len(list(_get_medicines())) - 1,
                        on_click=on_next,
                        color=Color.primary,
                        style={
                            "color": "white",
                            # Show the tooltip even if the button is disabled
                            "pointer-events": "auto",
                        },
                    )

                    if (
                        is_medicine_disabled()
                        or medicine_index.value >= len(list(_get_medicines())) - 1
                    ):
                        return

                    if can_go_next_medicine.value:
                        tooltip = "Move to the next medicine"
                    else:
                        tooltip = (
                            "Fill "
                            + ", ".join(
                                [
                                    f"'{field.title().replace('_', ' ')}'"
                                    for field in get_item().get_missing_fields()
                                ]
                            )
                            + " before moving to the next medicine"
                        )

                    solara.Tooltip(tooltip, children=[button])

    @components.component
    def Viewer() -> None:  # noqa: C901, PLR0915
        color = "lightblue"

        progress: solara.Reactive[bool | int] = solara.use_reactive(value=False)

        is_delete_all_confirmation_open = solara.use_reactive(value=False)
        is_delete_confirmation_open = solara.use_reactive(value=False)
        is_refresh_all_confirmation_open = solara.use_reactive(value=False)
        is_refresh_confirmation_open = solara.use_reactive(value=False)

        def on_file(files_list: list[File]) -> None:
            files = set(files_list)
            removed = set()

            for file in files:
                if file.type in ACCEPTED_FILE_TYPES:
                    continue

                removed.add(file)
                alert.warning(f"Ignored unsupported file: {file.name}")

            if len(files) == len(removed):
                return

            data = extract(files)
            if len(data) == 0:
                return

            work.value = storage.Work(name=work_name, data=data)
            work.value.save()

            data_index.value = 0
            field_data.value = work.value[data_index.value]
            medicine_index.value = field_data.value.medicine_index
            field_medicines.value = field_data.value.medicines

        @handle_error
        def extract(
            files: Iterable[File], *, from_cache: bool | list[bool] = True
        ) -> list[storage.Data]:
            files_list = list(files)
            if isinstance(from_cache, bool):
                from_cache = [from_cache] * len(files_list)
            elif len(from_cache) != len(files_list):
                raise ValueError("'from_cache' must have the same length as 'files'")

            progress.value = 1
            is_disabled.value = True

            prescriptions: list[prescription.Prescription] = []
            for i, file in enumerate(files):
                try:
                    p, is_from_cache = prescription.extract(
                        file, work_name=work_name, from_cache=from_cache[i]
                    )
                    prescriptions.append(p)
                    if is_from_cache:
                        alert.info(
                            f"Prescription '{file.name}' was loaded from the storage."
                        )
                except RateLimitError:
                    alert.error(
                        "You have reached your daily limit for the "
                        f"prescription '{file.name}'. "
                        "Please try again tomorrow."
                    )
                    break
                except PrescriptionError as e:
                    alert.error(
                        f"Failed to extract the prescription '{file.name}': {e}"
                    )
                except Exception:
                    alert.error(
                        "Something went wrong for the "
                        f"prescription '{file.name}'. "
                        f"Please try again later."
                    )
                    logger.exception("")

                progress.value = int((i + 1) / len(files_list) * 100)

            progress.value = 100

            data = [
                p.to_data(
                    work_name=work_name,
                    is_seen=i == 0,
                )
                for p in prescriptions
            ]

            progress.value = False
            is_disabled.value = len(data) == 0

            return data

        @handle_error
        def scan() -> None:
            if not platform.IS_WINDOWS:
                alert.error("This feature is only available on Windows.")
                return

            from nutramate_ui_agent.api.scanner import ScannerManager

            try:
                images = ScannerManager().start_scan()
            except Exception:
                alert.error("Something went wrong while scanning prescriptions.")
                logger.exception("")
                return

            if len(images) == 0:
                alert.info("No prescriptions scanned from the connected scanner.")
                return

            files: list[File] = []
            for i, image in enumerate(images):
                data_name = f"{i}.pdf"
                data_path = work.value.path / data_name

                data_path.mkdir(parents=True, exist_ok=True)
                image.save(str(data_path))

                files.append(
                    File(
                        name=data_name,
                        size=data_path.stat().st_size,
                        type_="application/pdf",
                        data=data_path,
                    )
                )

            work.value.replace(name=work_name, data=[*work.value.data, *extract(files)])

        with components.Section(color=color, fill=True):
            if progress.value:
                with solara.Column(
                    style={
                        "width": "100%",
                        "height": "100%",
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
                    components.ProgressCircular(
                        progress.value,
                    )
                return
            if field_data.value.corrected_prescription_file.size == 0:
                components.FileDrop(file_types=ACCEPTED_FILE_TYPES, on_change=on_file)
                with solara.Tooltip("Scan prescriptions from the connected scanner"):
                    solara.Button("Scan Prescriptions", on_click=scan).meta(
                        ref="scan_button"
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

                @components.component
                def PrescriptionSelector() -> None:
                    if not field_data.value.are_required_filled():
                        tooltip = (
                            "Fill "
                            + ", ".join(
                                [
                                    f"'{f.title().replace('_', ' ')}'"
                                    for f in (field_data.value.get_missing_fields())
                                ]
                            )
                            + " before moving to a different prescription"
                        )
                    elif not all(m.is_seen for m in _get_medicines()):
                        tooltip = (
                            "Check all medicines before moving to a "
                            "different prescription"
                        )
                    else:
                        tooltip = "Move to a different prescription"

                    with solara.Row(
                        style={
                            "background-color": "transparent",
                            "width": "100%",
                            "align-items": "center",
                        }
                    ):
                        with (
                            solara.Tooltip(
                                tooltip.replace("a different", "the previous")
                            ),
                            solara.Column(),
                        ):
                            solara.Button(
                                "Previous",
                                disabled=data_index.value <= 0 or not _can_navigate(),
                                on_click=lambda: _navigate(
                                    max(0, data_index.value - 1)
                                ),
                            )

                        if field_data.value.is_sent_successfully:
                            bg_color = "#90EE90"  # light green
                        elif field_data.value.is_sent_unsuccessfully:
                            bg_color = "#F08080"  # light coral
                        else:
                            bg_color = "#FFFFE0"  # light yellow

                        with (
                            solara.Tooltip(tooltip),
                            solara.Column(style={"width": "100%"}),
                        ):
                            values = list(work.value.data)

                            if len(values) > 0:
                                values[data_index.value] = field_data.value

                            components.Select(
                                label="Prescription",
                                disabled=not _can_navigate(),
                                index=data_index.value,
                                values=[
                                    field_data.value.title
                                    if i == data_index.value
                                    else d.title
                                    for i, d in enumerate(work.value.data)
                                ],
                                on_value=lambda index, _: _navigate(index),
                                background_color=bg_color,
                            )

                        with (
                            solara.Tooltip(tooltip.replace("a different", "the next")),
                            solara.Column(),
                        ):
                            solara.Button(
                                "Next",
                                disabled=data_index.value >= len(work.value) - 1
                                or not _can_navigate(),
                                on_click=lambda: _navigate(
                                    min(len(work.value) - 1, data_index.value + 1)
                                ),
                            )

                PrescriptionSelector()

                if len(work.value) > 1:
                    with solara.Row(style={"background-color": "transparent"}):
                        with solara.Tooltip(
                            "Re-extract all prescriptions in this workspace"
                        ):
                            solara.Button(
                                "Re-extract All",
                                on_click=lambda: is_refresh_all_confirmation_open.set(
                                    True
                                ),
                                disabled=is_disabled.value,
                                color="success",
                            )

                        def on_ok() -> None:
                            _save_all()
                            work.value = work.value.replace(
                                data=extract(
                                    [d.prescription_file for d in work.value],
                                    from_cache=False,
                                )
                            )

                            data_index.value = 0
                            field_data.value = work.value[data_index.value]
                            medicine_index.value = 0
                            field_medicines.value = field_data.value.medicines

                            _save_all()

                        solara.lab.ConfirmationDialog(
                            is_refresh_all_confirmation_open,
                            ok=solara.Button("Yes", color="error"),
                            cancel="No",
                            on_ok=on_ok,
                            content=(
                                "Are you sure you want to re-extract all "
                                "prescriptions? Your changes will be lost."
                            ),
                        )

                        with solara.Tooltip(
                            "Delete all prescriptions from this workspace"
                        ):
                            solara.Button(
                                "Delete All",
                                on_click=lambda: is_delete_all_confirmation_open.set(
                                    True
                                ),
                                disabled=is_disabled.value,
                                color="error",
                            )

                        def on_clear_all() -> None:
                            old_work = work.value
                            _reset()
                            old_work.clear_data()

                        solara.lab.ConfirmationDialog(
                            is_delete_all_confirmation_open,
                            ok=solara.Button("Yes", color="error"),
                            cancel="No",
                            on_ok=on_clear_all,
                            content=(
                                "Are you sure you want to delete all prescriptions? "
                                "Your changes will be lost."
                            ),
                        )

            components.PDFViewer(
                field_data.value.corrected_prescription_file.data,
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

                def on_more(files: list[File]) -> None:
                    _save_all()
                    old_work = work.value

                    work.value = old_work.replace(
                        data=[*old_work.data, *extract(files)]
                    )

                    data_index.value = len(old_work)
                    field_data.value = work.value[data_index.value]
                    medicine_index.value = 0
                    field_medicines.value = field_data.value.medicines

                    _save_all()

                with (
                    solara.Tooltip("Add more prescriptions to this workspace"),
                    solara.Column(),
                ):
                    activator = solara.Button("Add More", disabled=is_disabled.value)
                    with components.Menu(activator):
                        with (
                            solara.Tooltip("Select files to upload"),
                            solara.Column(),
                            components.FileUpload(
                                file_types=ACCEPTED_FILE_TYPES,
                                on_change=on_more,
                            ),
                        ):
                            solara.Button("Select Files", block=True)

                        with solara.Tooltip(
                            "Scan prescriptions from the connected scanner"
                        ):
                            solara.Button(
                                "Scan Prescriptions", on_click=scan, block=True
                            )

                if len(work.value) > 1:
                    with solara.Tooltip(
                        "Continue to send the next prescription to the Kroll "
                        "even if the previous one failed"
                    ):
                        components.Checkbox(
                            "Continue When Failed",
                            disabled=is_disabled.value,
                            value=continue_with_error.value,
                            on_value=lambda value: continue_with_error.set(value),
                        )
                with solara.Row(style={"background-color": "transparent"}):
                    with solara.Tooltip(
                        f"Re-extract the prescription '{field_data.value.title}' "
                        "from this workspace"
                    ):
                        solara.Button(
                            "Re-extract",
                            on_click=lambda: is_refresh_confirmation_open.set(True),
                            disabled=is_disabled.value,
                            color="success",
                        )

                    def on_ok() -> None:
                        _save_all()

                        data = extract(
                            [field_data.value.prescription_file], from_cache=False
                        )

                        work.value[data_index.value] = data[0]
                        field_data.value = work.value[data_index.value]
                        medicine_index.value = 0
                        field_medicines.value = field_data.value.medicines

                        _save_all()

                    solara.lab.ConfirmationDialog(
                        is_refresh_confirmation_open,
                        ok=solara.Button("Yes", color="error"),
                        cancel="No",
                        on_ok=on_ok,
                        content=(
                            "Are you sure you want to re-extract the prescription "
                            f"'{field_data.value.title}'? "
                            "Your changes will be lost."
                        ),
                    )

                    with solara.Tooltip(
                        f"Delete the prescription '{field_data.value.title}' "
                        "from this workspace"
                    ):
                        solara.Button(
                            "Delete",
                            on_click=lambda: is_delete_confirmation_open.set(True),
                            disabled=is_disabled.value,
                            color="error",
                        )

                    def on_delete() -> None:
                        data = field_data.value

                        if len(work.value) == 1:
                            _reset()
                            data.delete()
                            return

                        new_work = work.value.replace(
                            data=[
                                d
                                for i, d in enumerate(work.value)
                                if i != data_index.value
                            ]
                        )

                        data_index.value = min(data_index.value, len(new_work) - 1)
                        field_data.value = work.value[data_index.value]
                        medicine_index.value = field_data.value.medicine_index
                        field_medicines.value = field_data.value.medicines

                        work.value = new_work

                        data.delete()

                    solara.lab.ConfirmationDialog(
                        is_delete_confirmation_open,
                        ok=solara.Button("Yes", color="error"),
                        cancel="No",
                        on_ok=on_delete,
                        content=(
                            "Are you sure you want to delete the prescription "
                            f"'{field_data.value.title}'? "
                            "Your changes will be lost."
                        ),
                    )

    @components.component
    def Controller() -> None:  # noqa: C901, PLR0915
        color = "lightblue"
        row_style = {"background-color": "transparent", "align-items": "center"}

        options = field_data.value.get_adjudication_decision_options()
        option = (
            options[0]
            if len(work.value) == 0 or not field_data.value.adjudication_decision
            else field_data.value.adjudication_decision
        )

        def on_submit() -> None:
            is_submitting.value = True
            is_disabled.value = True

            try:
                _submit(data_index.value)
            except Exception:
                logger.exception(msg="")
            finally:
                is_submitting.value = False
                is_disabled.value = False

        @solara.lab.task
        def on_submit_all() -> None:
            is_submitting.value = True
            is_disabled.value = True

            for i in range(len(work.value)):
                try:
                    _submit(i)
                except Exception:
                    logger.exception("")

                    if not continue_with_error.value:
                        break

            is_submitting.value = False
            is_disabled.value = False

        def update(**changes: object) -> None:
            field_data.value = field_data.value.replace(**changes)
            work.value[data_index.value] = field_data.value

        def get_submit_disabled_reason(
            data: storage.Data, medicines: Sequence[storage.Medicine]
        ) -> str | None:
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
            with (
                rv.RadioGroup(
                    row=True,
                    color=Color.primary,
                    disabled=is_disabled.value,
                    v_model=option,
                    hide_details=True,
                    style_="margin: 0; padding: 0;",
                ) as group,
                solara.Row(
                    justify="space-evenly",
                    style=row_style,
                ),
            ):
                for option in options:
                    rv.Radio(
                        label=option,
                        value=option,
                        color=Color.primary,
                        style_="white-space: nowrap;",
                    )

                rv.use_event(
                    group, "change", lambda *args: update(adjudication_decision=args[2])
                )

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

                submit_disabled_reason = (
                    get_submit_disabled_reason(field_data.value, field_medicines.value)
                    or ""
                )

                submit_button_kwargs = {
                    "loading": is_submitting.value,
                    "color": Color.primary,
                    "style": {
                        "color": "white",
                        "pointer-events": "auto",  # show tooltip even when disabled
                    },
                }

                button = solara.Button(
                    "Submit",
                    on_click=on_submit,
                    disabled=not _can_navigate() or len(submit_disabled_reason) != 0,
                    **submit_button_kwargs,
                )

                if not is_disabled.value:
                    solara.Tooltip(
                        submit_disabled_reason
                        or f"Send prescription '{field_data.value.title}' to Kroll",
                        children=[button],
                    )

                if len(work.value) <= 1:
                    return

                submit_all_disabled_reason = ""

                for i, d in enumerate(work.value):
                    data = field_data.value if i == data_index.value else d
                    medicines = (
                        field_medicines.value if i == data_index.value else d.medicines
                    )
                    submit_all_disabled_reason = (
                        get_submit_disabled_reason(data, medicines) or ""
                    )
                    if submit_all_disabled_reason:
                        break

                button = solara.Button(
                    "Submit All",
                    on_click=on_submit_all,
                    disabled=not _can_navigate()
                    or len(submit_all_disabled_reason) != 0,
                    **submit_button_kwargs,
                )

                if is_disabled.value:
                    return

                solara.Tooltip(
                    submit_all_disabled_reason or "Send all prescriptions to Kroll",
                    children=[button],
                )

    with solara.Row(
        gap=Style.gap,
        style={
            "width": "100%",
            "height": "100%",
        },
    ):
        with components.Head():
            solara.Title("NutraMate AI")

        if is_submitting.value:
            components.Overlay()

        with solara.Column(
            gap=Style.gap,
            style={
                "width": "100%",
            },
        ):
            Viewer().meta(ref="viewer")

        with solara.Column(
            gap=Style.gap,
            style={
                "width": "100%",
            },
        ):
            Patient().meta(ref="patient")
            # Doctor().meta(ref="doctor")  # noqa: ERA001
            Medicines().meta(ref="medicines")
            Controller().meta(ref="controller")
