"""Pages to manage all prescriptions."""

import logging
from collections.abc import Callable
from datetime import datetime
from typing import ParamSpec, TypeVar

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
from nutramate_ui_agent.utils import File, alert, handle_error, platform, to_ordinal
from nutramate_ui_agent.utils.platform import OperatingSystem
from nutramate_ui_agent.utils.themes import Color

__all__ = [
    "Page",
]

T = TypeVar("T")
P = ParamSpec("P")

logger = logging.getLogger(__name__)

search_query = solara.reactive("")
sort_by = solara.reactive(0)
is_descending = solara.reactive(value=False)


@components.page
def Page() -> None:  # noqa: C901, PLR0915
    """Page to manage all prescriptions."""
    headers = ["Name", "Number of Documents", "Updated At"]

    router = solara.use_router()

    works: solara.Reactive[list[storage.Work]] = solara.use_reactive([])
    work_name = solara.use_reactive("")

    is_input_dialog_open = solara.use_reactive(value=False)

    is_loading = solara.use_reactive(value=False)
    show_overlay = solara.use_reactive(value=False)
    work_name_error = solara.use_reactive("")

    solara.use_effect(lambda: works.set(list(storage.load_all())), [])

    def handle_overlay(func: Callable[P, T]) -> Callable[P, T]:
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            show_overlay.value = True

            try:
                return func(*args, **kwargs)
            finally:
                show_overlay.value = False

        return wrapper

    @components.component
    def WorkCard(index: int, work: storage.Work) -> None:
        is_delete_confirmation_open = solara.use_reactive(value=False)

        @handle_error(router=router)
        def delete() -> None:
            is_loading.value = True
            try:
                work.delete()
            except Exception:
                alert.error(f"Something went wrong while deleting work '{work.name}'.")
                logger.exception("")
                is_loading.value = False
                return

            works.value = [
                *works.value[:index],
                *works.value[index + 1 :],
            ]

            alert.success(f"Work '{work.name}' deleted.")
            is_loading.value = False

        @handle_error(router=router)
        def on_delete() -> None:
            if len(work) == 0:
                delete()
                return

            is_delete_confirmation_open.value = True

        with solara.Card(title=work.name).meta(ref="work_card"):
            with solara.Column(style={"margin-bottom": "1rem !important"}).meta(
                ref="work_card_content"
            ):
                with solara.Row():
                    solara.Text("Number of Documents:", style={"font-weight": "bold"})
                    solara.Text(str(len(work))).meta(ref="num_documents")

                with solara.Row():
                    solara.Text("Updated At:", style={"font-weight": "bold"})
                    rv.Html(
                        tag="time",
                        attributes={"datetime": work.updated_at.isoformat()},
                        children=[
                            work.updated_at.strftime(
                                f"%a, %b {to_ordinal(work.updated_at.day)}, %Y, %I:%M%p"
                            ).replace(" 0", " ")
                        ],
                    ).meta(ref="updated_at")

            with solara.Row(justify="space-between").meta(ref="work_card_actions"):
                with solara.Link(f"/work/{work.name}"):
                    solara.Button(
                        "Go",
                        color=Color.primary,
                        disabled=is_loading.value,
                        outlined=True,
                    )

                solara.Button(
                    "Delete",
                    color="error",
                    disabled=is_loading.value,
                    on_click=on_delete,
                    outlined=True,
                ).meta(ref="delete_button")

        solara.lab.ConfirmationDialog(
            is_delete_confirmation_open,
            content=f"Are you sure you want to delete work '{work.name}'?",
            cancel=solara.Button("Cancel", disabled=is_loading.value),
            ok=solara.Button(
                "Delete",
                color="error",
                disabled=is_loading.value,
                loading=is_loading.value,
                on_click=delete,
            ),
        ).meta(ref="delete_confirmation_dialog")

    @components.component
    def WorkContainer() -> None:
        if sort_by.value is not None:

            @handle_error(router=router)
            def key(work: storage.Work) -> str | int | datetime:
                match sort_by.value:
                    case 0:
                        return work.name
                    case 1:
                        return len(work)
                    case _:
                        return work.updated_at

            works.value = sorted(
                works.value,
                key=key,
                reverse=is_descending.value,
            )

        with solara.GridFixed():
            for i, work in enumerate(works.value):
                if search_query.value not in work.name:
                    continue

                WorkCard(i, work)

    @handle_error(router=router)
    def create() -> None:
        is_loading.value = True
        work_name.value = work_name.value.strip()

        if len(work_name.value) == 0:
            alert.error("Work Name cannot be empty.")
            return

        if storage.has(work_name.value):
            alert.error(f"Work '{work_name.value}' already exists.")
            return

        try:
            work = storage.create(work_name.value)
        except Exception:
            alert.error(f"Something went wrong while creating work '{work_name}'.")
            logger.exception("")
            is_loading.value = False
            return

        works.value = [
            *works.value,
            work,
        ]

        alert.success(f"Work '{work_name.value}' created.")

        work_name.value = ""
        is_loading.value = False

    @handle_error(router=router)
    @handle_overlay
    def collect() -> None:
        if platform.get() != OperatingSystem.WINDOWS:
            alert.error("This feature is only available on Windows.")
            return

        try:
            work = kroll.collect_inbound_data()
        except KrollError as e:
            alert.error(f"Could not collect prescriptions from Kroll: {e}")
            logger.exception("")
            return
        except Exception:
            alert.error(
                "Something went wrong while collecting prescription from Kroll."
            )
            logger.exception("")
            return

        alert.success(
            f"Created a work '{work.name}' with collected prescriptions from Kroll."
        )
        router.push(f"/work/{work.name}")

    @handle_error(router=router)
    @handle_overlay
    def scan() -> None:
        if platform.get() != OperatingSystem.WINDOWS:
            alert.error("This feature is only available on Windows.")
            return

        from nutramate_ui_agent.api.scanner import AutoScanner, ScannerNotFoundError

        try:
            docs = AutoScanner().scan_documents()
        except ScannerNotFoundError:
            alert.error("Could not find a connected scanner.")
            logger.exception("")
            return
        except Exception:
            alert.error("Something went wrong while scanning prescriptions.")
            logger.exception("")
            return

        if len(docs) == 0:
            alert.info("No prescriptions scanned from the connected scanner.")
            return

        work = storage.create(
            "Scanned_" + datetime.now().astimezone().strftime("%Y%m%d%H%M%S")
        )

        for doc in docs:
            data_name = f"{datetime.now().astimezone().strftime('%Y%m%d%H%M%S')}.jpg"
            logger.debug("Scanned document name: %s", data_name)
            data_path = work.path / data_name

            data_path.mkdir(parents=True, exist_ok=True)
            file_path = data_path / data_name

            doc.save(file_path)

            try:
                p, _ = prescription.extract(
                    File(
                        name=data_name,
                        size=file_path.stat().st_size,
                        type_="image/jpg",
                        data=file_path,
                    ),
                    work_name=work.name,
                )
            except RateLimitError:
                alert.error(
                    "You have reached your daily limit for the "
                    f"prescription '{data_name}'. "
                    "Please try again tomorrow."
                )
                break
            except PrescriptionError as e:
                alert.error(f"Failed to extract the prescription '{data_name}': {e}")
                break
            except Exception:
                alert.error(
                    "Something went wrong for the "
                    f"prescription '{data_name}'. "
                    f"Please try again later."
                )
                logger.exception("")
                break

            work.append(p.to_data(work_name=work.name))

        if len(work) == 0:
            work.delete()
            alert.info("No work created because no prescription was processed.")
            return

        work.save()
        works.value = [*works.value, work]
        alert.success(f"Created a work '{work.name}' with scanned prescriptions.")

    with solara.Column(style={"height": "100%", "width": "100%"}):
        if show_overlay.value:
            components.Overlay()

        with solara.Row(justify="space-between").meta(ref="toolbar"):
            rv.TextField(
                label="Search",
                prepend_inner_icon="mdi-magnify",
                color=Color.primary,
                disabled=is_loading.value,
                v_model=search_query.value,
                on_v_model=search_query.set,
            )

            with solara.Row():
                components.Select(
                    label="Sort By",
                    index=sort_by.value,
                    disabled=is_loading.value,
                    values=headers,
                    on_value=lambda i, _: sort_by.set(i),
                    filled=False,
                    style={"border": "none"},
                )

                switch = rv.Switch(
                    label="Descending",
                    value=is_descending.value,
                    disabled=is_loading.value,
                    color=Color.primary,
                )

                rv.use_event(switch, "change", lambda *args: is_descending.set(args[2]))

        rv.Divider()

        with (
            solara.Column(style={"position": "relative", "height": "100%"}),
            solara.Column(
                style={
                    "position": "absolute",
                    "top": "0",
                    "left": "0",
                    "right": "0",
                    "bottom": "0",
                    "overflow": "auto",
                }
            ),
        ):
            if len(works.value) > 0:
                WorkContainer()
            else:
                solara.Text("No works found. Add a work to get started.")

        rv.Divider()

        with solara.Row(justify="end"):
            with solara.Tooltip("Scan prescriptions from the connected scanner"):
                solara.Button(
                    "Scan Prescriptions",
                    disabled=is_loading.value or show_overlay.value,
                    loading=show_overlay.value,
                    on_click=lambda: scan(),
                ).meta(ref="scan_button")
            with solara.Tooltip("Load inbound prescriptions from Kroll"):
                solara.Button(
                    "Load Inbound Prescriptions",
                    disabled=is_loading.value or show_overlay.value,
                    loading=show_overlay.value,
                    on_click=lambda: collect(),
                ).meta(ref="collect_button")

            solara.Button(
                "Add Work",
                on_click=lambda: is_input_dialog_open.set(True),
                disabled=is_loading.value,
                color=Color.primary,
                style={"color": "white"},
            ).meta(ref="add_work_button")

        with solara.lab.ConfirmationDialog(
            is_input_dialog_open,
            title="Add Work",
            cancel=solara.Button(
                "Cancel", disabled=is_loading.value, on_click=lambda: work_name.set("")
            ),
            ok=solara.Button(
                "Add",
                color=Color.primary,
                disabled=is_loading.value
                or len(work_name.value.strip()) == 0
                or len(work_name_error.value) > 0,
                loading=is_loading.value,
                on_click=create,
                style={"color": "white"},
            ),
            persistent=len(work_name.value.strip()) > 0,
        ).meta(ref="add_work_dialog"):

            def on_work_name_change(value: str) -> None:
                work_name.value = value.strip()
                if len(work_name.value) == 0:
                    work_name_error.value = "Work Name cannot be empty."
                elif storage.has(work_name.value):
                    work_name_error.value = f"Work '{work_name.value}' already exists."
                else:
                    work_name_error.value = ""

            solara.InputText(
                "Work Name",
                value=work_name.value,
                on_value=on_work_name_change,
                disabled=is_loading.value,
                error=work_name_error.value,
                continuous_update=True,
            )
