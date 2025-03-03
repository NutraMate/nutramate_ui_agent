"""Page to update and send the prescriptions to Kroll."""

import logging
from collections.abc import Iterable
from dataclasses import asdict, replace
from typing import Any

import solara
import solara.lab
from reacton import ipyvuetify as rv

import components
import hooks
from api import kroll, prescription
from api.exceptions import KrollError, PrescriptionError, RateLimitError
from components.inputs import File
from utils import alert
from utils.themes import Color, Style

logger = logging.getLogger(__name__)

ACCEPTED_FILE_TYPES = {"application/pdf", "image/jpeg", "image/png", "image/tiff"}

SECTION_GAP = "0.5rem"


@solara.component
def Section(
    *,
    color: str,
    children: solara.Any | None = None,
    fill: bool = False,
) -> None:
    """Section component for the review page.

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
        "padding": SECTION_GAP,
        "border-radius": Style.border_radius,
        "box-shadow": "1px 1px 3px 0px rgba(0, 0, 0, 0.2)",
    }

    if fill:
        style["height"] = "100%"

    solara.Div(children=children, style=style)


is_disabled = solara.reactive(value=True)
is_loading = solara.reactive(value=False)
continue_with_error = solara.reactive(value=False)

field_data = hooks.reactive_seq(kroll.Data)
current_field_data = solara.reactive(kroll.Data())

current_medicines = hooks.reactive_seq(kroll.Medicine)


def _clear_all_prescriptions() -> None:
    field_data.clear()
    current_field_data.value = kroll.Data()
    current_medicines.clear()

    is_disabled.value = True
    is_loading.value = False


def _can_navigate() -> bool:
    return (
        not is_disabled.value
        and current_field_data.value.are_required_filled()
        and all(m.is_seen for m in current_medicines)
    )


@solara.component
def Page() -> None:  # noqa: C901, PLR0915
    """Review page."""

    @solara.component
    def Patient() -> None:
        color = "lightyellow"

        is_patient_disabled = is_disabled.value or current_field_data.value.is_sent

        def on_change(**changes: dict[str, Any]) -> None:
            new_patient = replace(current_field_data.value.patient, **changes)
            current_field_data.value = replace(
                current_field_data.value, patient=new_patient
            )
            field_data.item = current_field_data.value

        with (
            Section(color=color),
            solara.Row(
                gap=SECTION_GAP, style={"background-color": color, "width": "100%"}
            ),
        ):
            components.RequiredInputText(
                "Patient First Name",
                value=current_field_data.value.patient.first_name,
                disabled=is_patient_disabled,
                on_value=lambda value: on_change(first_name=value),
            )
            components.RequiredInputText(
                "Patient Last Name",
                value=current_field_data.value.patient.last_name,
                disabled=is_patient_disabled,
                on_value=lambda value: on_change(last_name=value),
            )
            components.RequiredInputText(
                "PHN",
                value=current_field_data.value.patient.phn,
                disabled=is_patient_disabled,
                on_value=lambda value: on_change(phn=value),
            )

    @solara.component
    def Doctor() -> None:
        color = "pink"

        is_doctor_disabled = is_disabled.value or current_field_data.value.is_sent

        def on_change(**changes: dict[str, Any]) -> None:
            new_doctor = replace(current_field_data.value.doctor, **changes)
            current_field_data.value = replace(
                current_field_data.value, doctor=new_doctor
            )
            field_data.item = current_field_data.value

        with (
            Section(color=color),
            solara.Row(gap=SECTION_GAP, style={"background-color": color}),
        ):
            components.RequiredInputText(
                "Doctor First Name",
                value=current_field_data.value.doctor.first_name,
                disabled=is_doctor_disabled,
                on_value=lambda value: on_change(first_name=value),
            )
            components.RequiredInputText(
                "Doctor Last Name",
                value=current_field_data.value.doctor.last_name,
                disabled=is_doctor_disabled,
                on_value=lambda value: on_change(last_name=value),
            )
            components.RequiredInputText(
                "Doctor Phone",
                value=current_field_data.value.doctor.phone,
                disabled=is_doctor_disabled,
                on_value=lambda value: on_change(phone=value),
            )

    @solara.component
    def Medicines() -> None:  # noqa: C901, PLR0915
        color = "lightgreen"
        row_style = {
            "background-color": color,
            "align-items": "center",
        }
        font_style = {"font-size": "1.5rem"}

        def get_item() -> kroll.Medicine:
            current_medicines.index = min(
                max(0, len(current_medicines) - 1), current_medicines.index
            )

            return (
                kroll.Medicine()
                if current_medicines.is_empty()
                else current_medicines.item
            )

        def is_medicine_disabled() -> bool:
            return (
                is_disabled.value
                or current_medicines.is_empty()
                or current_field_data.value.is_sent
            )

        can_go_next_medicine = solara.use_reactive(
            False if is_disabled.value else get_item().are_required_filled()
        )

        def calculate_total_quantity(medicine: kroll.Medicine) -> int:
            return medicine.quantity * (medicine.refills + 1)

        total_quantity = solara.use_reactive(
            0 if current_medicines.is_empty() else calculate_total_quantity(get_item())
        )

        def update_item(**changes: dict[str, Any]) -> None:
            current_medicines.item = replace(get_item(), **changes)

            field_data.item = replace(field_data.item, medicines=[*current_medicines])
            current_field_data.value = field_data.item

            total_quantity.value = calculate_total_quantity(get_item())

            can_go_next_medicine.value = (
                not is_disabled.value and get_item().are_required_filled()
            )

        def on_create() -> None:
            current_medicines.append(kroll.Medicine(name="New"))

            update_item()

        with Section(color=color, fill=True):
            with solara.Row(justify="space-between", style=row_style):
                with solara.Row(style=row_style):
                    solara.Text(
                        "Number of medicines:",
                        style=font_style,
                    )

                    text = solara.Text(
                        f"{0 if is_disabled.value else len(current_medicines)}",
                        style={
                            **font_style,
                            "background-color": "white",
                            "padding": "0 0.5rem",
                            "border": "1px solid grey",
                            "border-radius": Style.border_radius,
                        },
                    )
                    if not is_disabled.value and not current_medicines.is_empty():
                        with solara.GridFixed(
                            columns=min(10, len(current_medicines)),
                        ) as group:
                            [
                                rv.Chip(
                                    children=[rv.Text(children=[m.name])],
                                    color="white",
                                )
                                for m in current_medicines
                            ]
                        solara.Tooltip(group, children=[text])

                with solara.Row(style=row_style):
                    button = solara.IconButton(
                        "mdi-minus-circle",
                        disabled=is_medicine_disabled(),
                        large=True,
                        color="error",
                        on_click=lambda: None,
                    )

                    with solara.lab.Menu(button), solara.Column(gap="0"):
                        for i, medicine in enumerate(current_medicines):

                            def on_delete(i: int = i) -> None:
                                new_medicines = [
                                    m for j, m in enumerate(current_medicines) if j != i
                                ]

                                new_current_field_data = replace(
                                    current_field_data.value, medicines=new_medicines
                                )

                                field_data.item = new_current_field_data
                                current_field_data.value = new_current_field_data
                                current_medicines.value = new_medicines

                                update_item()

                            with solara.Tooltip(f"Delete {medicine.name}"):
                                solara.Button(medicine.name, on_click=on_delete)

                    with solara.Tooltip("Create a new medicine"):
                        solara.IconButton(
                            "mdi-plus-circle",
                            on_click=on_create,
                            disabled=(
                                is_disabled.value or current_field_data.value.is_sent
                            ),
                            large=True,
                            color="info",
                        )
            rv.Divider()

            with solara.Row(gap=SECTION_GAP, style=row_style):
                components.RequiredInputText(
                    "Medicine Name",
                    value=get_item().name,
                    disabled=is_medicine_disabled(),
                    on_value=lambda value: update_item(name=value),
                )
                components.InputText(
                    "Strength",
                    value=get_item().strength,
                    disabled=is_medicine_disabled(),
                    on_value=lambda value: update_item(strength=value),
                )
                components.InputText(
                    "Form",
                    value=get_item().form,
                    disabled=is_medicine_disabled(),
                    on_value=lambda value: update_item(form=value),
                )

            with solara.Row(gap=SECTION_GAP, style=row_style):
                components.RequiredInputText(
                    "Sig instruction",
                    value=get_item().sig_instruction,
                    disabled=is_medicine_disabled(),
                    on_value=lambda value: update_item(sig_instruction=value),
                )

            with solara.Row(gap=SECTION_GAP, style=row_style):
                components.InputInt(
                    "Quantity",
                    value=get_item().quantity,
                    disabled=is_medicine_disabled(),
                    on_value=lambda value: update_item(quantity=value),
                )
                solara.Text("\u00d7", style=font_style)
                solara.Text("(", style=font_style)
                components.InputInt(
                    "Refills",
                    value=get_item().refills,
                    disabled=is_medicine_disabled(),
                    on_value=lambda value: update_item(refills=value),
                )
                solara.Text("+", style=font_style)
                solara.Text("1", style=font_style)
                solara.Text(")", style=font_style)
                solara.Text("=", style=font_style)
                with solara.Tooltip("Total quantity"):
                    solara.Text(
                        str(total_quantity.value),
                        style={
                            **font_style,
                            "padding": "0 0.5rem",
                            "border": Style.border,
                            "border-radius": Style.border_radius,
                            "background-color": "white",
                        },
                    )

            with solara.Row(gap=SECTION_GAP, style=row_style):
                components.InputInt(
                    "Days",
                    value=get_item().days,
                    disabled=is_medicine_disabled(),
                    on_value=lambda value: update_item(days=value),
                )
                components.RequiredInputText(
                    "Route",
                    value=get_item().route,
                    disabled=is_medicine_disabled(),
                    on_value=lambda value: update_item(route=value),
                )

                def on_special_case(*, is_special_case: bool) -> None:
                    if not is_special_case:
                        update_item(dispense_in_pack_size=False)

                    update_item(is_special_case=is_special_case)

                components.Checkbox(
                    label="Special case",
                    value=get_item().is_special_case,
                    disabled=is_medicine_disabled(),
                    on_value=lambda value: on_special_case(is_special_case=value),
                )

            with solara.Row(gap=SECTION_GAP, style=row_style):
                components.InputText(
                    "Additional action",
                    value=get_item().additional_action,
                    disabled=is_medicine_disabled(),
                    on_value=lambda value: update_item(additional_action=value),
                )
                if get_item().is_special_case:
                    components.Checkbox(
                        label="Dispense in pack size",
                        disabled=is_medicine_disabled(),
                        value=get_item().is_special_case
                        and get_item().dispense_in_pack_size,
                        on_value=lambda value: update_item(dispense_in_pack_size=value),
                    )

            rv.Divider()

            with solara.Row(justify="space-between", style=row_style):

                def on_previous() -> None:
                    if current_medicines.index <= 0:
                        return

                    current_medicines.index -= 1

                    update_item()

                def on_next() -> None:
                    if (
                        not current_medicines.is_empty()
                        and current_medicines.index >= len(current_medicines) - 1
                    ):
                        return

                    current_medicines.index += 1

                    update_item(is_seen=True)

                with solara.Tooltip("Move to the previous medicine"):
                    solara.Button(
                        "Previous",
                        disabled=is_disabled.value
                        or current_medicines.is_empty()
                        or current_medicines.index == 0,
                        on_click=on_previous,
                    )

                rv.ProgressLinear(
                    value=(current_medicines.index + 1) / len(current_medicines) * 100
                    if current_medicines
                    else 0,
                    rounded=True,
                    height=10,
                    color=Color.primary,
                )

                solara.Text(
                    "0/0"
                    if current_medicines.is_empty()
                    else f"{current_medicines.index + 1}/{len(current_medicines)}",
                    style={
                        "font-weight": "bold",
                        "font-size": "1.5rem",
                    },
                )

                button = solara.Button(
                    "Next",
                    disabled=is_disabled.value
                    or current_medicines.is_empty()
                    or not can_go_next_medicine.value
                    or not current_medicines.index < len(current_medicines) - 1,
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
                    or current_medicines.index >= len(current_medicines) - 1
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

    @solara.component
    def Viewer() -> None:  # noqa: C901, PLR0915
        color = "lightblue"

        progress: solara.Reactive[bool | int] = solara.use_reactive(value=False)

        is_clear_confirmation_open = solara.use_reactive(value=False)
        is_refresh_all_confirmation_open = solara.use_reactive(value=False)
        is_refresh_confirmation_open = solara.use_reactive(value=False)

        def on_file(files: list[File]) -> None:
            files = set(files)
            removed = set()

            for file in files:
                if file.type in ACCEPTED_FILE_TYPES:
                    continue

                removed.add(file)
                alert.warning(f"Ignored unsupported file: {file.name}")

            if len(files) == len(removed):
                return

            extract(files)

        def extract(
            files: Iterable[File], *, from_cache: bool | list[bool] = True
        ) -> None:
            if isinstance(from_cache, bool):
                from_cache = [from_cache] * len(files)
            elif len(from_cache) != len(files):
                raise ValueError("'from_cache' must have the same length as 'files'")

            progress.value = 1
            is_disabled.value = True

            prescriptions: list[prescription.Prescription] = []
            for i, file in enumerate(files):
                try:
                    p, is_from_cache = prescription.extract(
                        file, from_cache=from_cache[i]
                    )
                    prescriptions.append(p)
                    if is_from_cache:
                        alert.info(
                            f"Prescription '{p.title}' was loaded from the storage."
                        )
                except RateLimitError:
                    alert.error(
                        "You have reached your daily limit for the prescription "
                        f"'{p.title}'. Please try again tomorrow."
                    )
                    break
                except PrescriptionError as e:
                    alert.error(f"Failed to extract the prescription '{p.title}': {e}")
                    logger.exception("")
                except Exception:
                    alert.error(
                        "Something went wrong for the prescription "
                        f"'{p.title}'. Please try again later."
                    )
                    logger.exception("")

                progress.value = int((i + 1) / len(files) * 100)

            progress.value = 100

            if len(prescriptions) == 0:
                is_disabled.value = False
                progress.value = False
                return

            data = [
                kroll.Data(
                    patient=kroll.Patient(**asdict(p.patient)),
                    doctor=kroll.Doctor(**asdict(p.doctor)),
                    medicines=[
                        kroll.Medicine(**asdict(m), is_seen=j == 0)
                        for j, m in enumerate(p.medicines)
                    ],
                    prescription_file=p.file,
                    storage_path=p.storage_path,
                    is_seen=i == 0,
                )
                for i, p in enumerate(prescriptions)
            ]

            field_data.index = 0
            field_data.value = data

            current_field_data.value = data[0]

            current_medicines.index = 0
            current_medicines.value = current_field_data.value.medicines

            is_disabled.value = False
            progress.value = False

        with Section(color=color, fill=True):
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
                        "background-color": color,
                        "color": Color.primary,
                    }
                ):
                    rv.ProgressCircular(
                        value=progress.value,
                        rotate=270,
                        size=100,
                        width=15,
                        color=Color.primary,
                        children=[f"{progress.value}%"],
                    )
                return
            if len(current_field_data.value.prescription_file.data) == 0:
                components.FileUpload(ACCEPTED_FILE_TYPES, on_change=on_file)
                return

            with solara.Row(
                style={
                    "background-color": color,
                    "padding-bottom": SECTION_GAP,
                    "align-items": "center",
                },
            ):

                @solara.component
                def PrescriptionSelector() -> None:
                    def on_prescription_selected(index: int) -> None:
                        if (
                            not isinstance(index, int)
                            or not _can_navigate()
                            or field_data.index == index
                        ):
                            return

                        field_data.item = replace(
                            current_field_data.value,
                            medicine_index=current_medicines.index,
                        )

                        field_data.index = index
                        field_data.item = replace(
                            field_data.item,
                            is_seen=True,
                        )

                        current_field_data.value = field_data.item

                        current_medicines.index = (
                            current_field_data.value.medicine_index
                        )
                        current_medicines.value = current_field_data.value.medicines

                    if not current_field_data.value.are_required_filled():
                        tooltip = (
                            "Fill "
                            + ", ".join(
                                [
                                    f"'{f.title().replace('_', ' ')}'"
                                    for f in (
                                        current_field_data.value.get_missing_fields()
                                    )
                                ]
                            )
                            + " before moving to a different prescription"
                        )
                    elif not all(m.is_seen for m in current_medicines):
                        tooltip = (
                            "Check all medicines before moving to a "
                            "different prescription"
                        )
                    else:
                        tooltip = "Move to a different prescription"

                    if current_field_data.value.is_sent:
                        bg_color = "#90EE90"  # light green
                    elif any(data.is_sent for data in field_data):
                        bg_color = "#F08080"  # light coral
                    else:
                        bg_color = "#FFFFE0"  # light yellow

                    with (
                        solara.Tooltip(
                            solara.Text(tooltip, style={"color": "black"}),
                            color="white",
                        ),
                        solara.Column(style={"width": "100%"}),
                    ):
                        select = rv.Select(
                            label="Prescription",
                            disabled=not _can_navigate(),
                            value={
                                "title": current_field_data.value.title,
                                "index": field_data.index,
                            },
                            items=[
                                {"title": d.title, "index": i}
                                for i, d in enumerate(field_data.value)
                            ],
                            item_text="title",
                            item_value="index",
                            hide_details=True,
                            color=Color.primary,
                            background_color=bg_color,
                            filled=True,
                            style_=(
                                f"border: {Style.border}; "
                                f"border-radius: {Style.border_radius}; "
                            ),
                        )

                    rv.use_event(
                        select,
                        "change",
                        lambda *args: on_prescription_selected(args[2]),
                    )

                PrescriptionSelector()

                with solara.Tooltip("Re-extract the prescription from the file"):

                    def on_ok() -> None:
                        files = [d.prescription_file for d in field_data.value]
                        index = field_data.index
                        _clear_all_prescriptions()

                        from_cache = [True] * len(files)
                        from_cache[index] = False
                        extract(files, from_cache=from_cache)

                    solara.Button(
                        "Re-extract",
                        on_click=lambda: is_refresh_confirmation_open.set(True),
                        disabled=is_disabled.value,
                        color="success",
                    )

                solara.lab.ConfirmationDialog(
                    is_refresh_confirmation_open,
                    ok=solara.Button("Yes", color="error"),
                    cancel="No",
                    on_ok=on_ok,
                    content=(
                        "Are you sure you want to re-extract the prescription "
                        f"'{current_field_data.value.title}'? "
                        "Your changes will be lost."
                    ),
                )

            components.PDFViewer(
                current_field_data.value.prescription_file.data,
                style={
                    "width": "100%",
                    "height": "100%",
                    "border-radius": Style.border_radius,
                },
            )

            with solara.Row(
                justify="space-between",
                style={
                    "background-color": color,
                    "padding-top": SECTION_GAP,
                    "align-items": "center",
                },
            ):
                with solara.Tooltip("Clear all prescriptions"):
                    solara.Button(
                        "Clear All",
                        on_click=lambda: is_clear_confirmation_open.set(True),
                        disabled=is_disabled.value,
                        color="error",
                    )
                solara.lab.ConfirmationDialog(
                    is_clear_confirmation_open,
                    ok=solara.Button("Yes", color="error"),
                    cancel="No",
                    on_ok=_clear_all_prescriptions,
                    content=(
                        "Are you sure you want to clear all prescriptions? "
                        "Your changes will be lost."
                    ),
                )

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

                with solara.Tooltip("Re-extract all prescriptions from the files"):

                    def on_ok() -> None:
                        files = [d.prescription_file for d in field_data.value]
                        _clear_all_prescriptions()
                        extract(files, from_cache=False)

                    solara.Button(
                        "Re-extract All",
                        on_click=lambda: is_refresh_all_confirmation_open.set(True),
                        disabled=is_disabled.value,
                        color="success",
                    )

                solara.lab.ConfirmationDialog(
                    is_refresh_all_confirmation_open,
                    ok=solara.Button("Yes", color="error"),
                    cancel="No",
                    on_ok=on_ok,
                    content=(
                        "Are you sure you want to re-extract all prescriptions? "
                        "Your changes will be lost."
                    ),
                )

    @solara.component
    def Controller() -> None:  # noqa: C901, PLR0915
        color = "lightblue"
        row_style = {"background-color": color, "align-items": "center"}

        options = current_field_data.value.get_adjudication_decision_options()

        data = (
            options[0]
            if field_data.is_empty()
            or not current_field_data.value.adjudication_decision
            else current_field_data.value.adjudication_decision
        )

        @solara.lab.task
        def on_submit() -> None:
            is_loading.value = True
            is_disabled.value = True

            has_error = False
            for i, data in enumerate(field_data):
                if data.is_sent:
                    continue

                try:
                    kroll.send(data)

                    field_data.value = [
                        *field_data.value[:i],
                        replace(data, is_sent=True),
                        *field_data.value[i + 1 :],
                    ]
                    if i == field_data.index:
                        current_field_data.value = field_data.item

                    alert.success(f"Prescription for '{data.title}' sent successfully!")
                except Exception as e:
                    has_error = True
                    if isinstance(e, KrollError):
                        alert.error(
                            f"Could not send the prescription of "
                            f"'{data.title}' to Kroll: {e}"
                        )
                    else:
                        alert.error(
                            "Something went wrong for the prescription of "
                            f"'{data.title}'. Please try again later."
                        )

                    logger.exception("")

                    if not continue_with_error.value:
                        break

            is_loading.value = False
            is_disabled.value = False

            if has_error:
                return

            _clear_all_prescriptions()

        def update(**changes: dict[str, Any]) -> None:
            current_field_data.value = replace(current_field_data.value, **changes)
            field_data.item = current_field_data.value

        with (
            Section(color=color),
            solara.Row(justify="space-between", style=row_style),
        ):
            with (
                rv.RadioGroup(
                    row=True,
                    color=Color.primary,
                    disabled=is_disabled.value,
                    v_model=data,
                    hide_details=True,
                    style_="margin: 0; padding: 0;",
                ) as group,
                solara.Row(
                    justify="space-evenly",
                    style=row_style,
                ),
            ):
                for option in options:
                    rv.Radio(label=option, value=option, color=Color.primary)

                rv.use_event(
                    group, "change", lambda *args: update(adjudication_decision=args[2])
                )

            with solara.Row(style=row_style):
                with solara.Tooltip(
                    "Ignore the previous progress of sending the "
                    f"prescription '{current_field_data.value.title}' "
                    "to Kroll and start over from the beginning"
                ):
                    components.Checkbox(
                        "Start Over",
                        value=current_field_data.value.start_over,
                        disabled=is_disabled.value,
                        on_value=lambda value: update(start_over=value),
                    )

                submit_disabled_reason = ""

                for data in field_data:
                    if not data.is_seen:
                        submit_disabled_reason = (
                            "Check the prescription "
                            f"'{data.title}' before sending to Kroll"
                        )
                        break
                    if not data.are_required_filled():
                        submit_disabled_reason = (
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
                        break
                    if not all(m.is_seen for m in data.medicines):
                        submit_disabled_reason = (
                            "Check all medicines for the prescription "
                            f"'{data.title}' before sending to Kroll"
                        )
                        break

                button = solara.Button(
                    "Submit",
                    on_click=on_submit,
                    disabled=not _can_navigate() or len(submit_disabled_reason) != 0,
                    loading=is_loading.value,
                    color=Color.primary,
                    style={
                        "color": "white",
                        "pointer-events": "auto",  # show tooltip even when disabled
                    },
                )

                if is_disabled.value:
                    return

                solara.Tooltip(
                    submit_disabled_reason or "Send all prescriptions to Kroll",
                    children=[button],
                )

    with solara.Row(
        gap=SECTION_GAP,
        style={
            "width": "100%",
            "height": "100%",
        },
    ):
        with solara.Div(style={"display": "none"}), solara.Head():
            solara.Title("NutraMate AI")
            solara.Meta(
                name="description",
                property="og:description",
                content="NutraMate AI Web Application",
            )

        with solara.Column(
            gap=SECTION_GAP,
            style={
                "width": "100%",
            },
        ):
            Viewer().meta(ref="viewer")

        with solara.Column(
            gap=SECTION_GAP,
            style={
                "width": "100%",
            },
        ):
            Patient().meta(ref="patient")
            Doctor().meta(ref="doctor")
            Medicines().meta(ref="medicines")
            Controller().meta(ref="controller")
