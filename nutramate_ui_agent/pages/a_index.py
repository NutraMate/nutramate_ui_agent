"""Pages to manage all prescriptions."""

import logging
from collections.abc import Callable
from datetime import datetime
from typing import ParamSpec, TypeVar, cast

import solara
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
from nutramate_ui_agent.api.scanner import (
    PaperJammedError,
    ScannerNotFoundError,
)
from nutramate_ui_agent.utils import (
    get_random_string,
    is_encrypting,
    to_ordinal,
)
from nutramate_ui_agent.utils.alert import alert
from nutramate_ui_agent.utils.constants import SIGN_IN_URL
from nutramate_ui_agent.utils.decorators import handle_error
from nutramate_ui_agent.utils.file import File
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


@components.page()
def Page() -> None:  # noqa: C901, PLR0915
    """Page to manage all prescriptions."""
    headers = ["Name", "Number of Documents", "Updated At"]

    router = solara.use_router()

    works: solara.Reactive[list[storage.WorkMetadata]] = solara.use_reactive([])
    work_name = solara.use_reactive("")

    is_input_dialog_open = solara.use_reactive(value=False)

    is_loading = solara.use_reactive(value=False)
    show_overlay = solara.use_reactive(value=False)
    overlay_progress: solara.Reactive[int | None] = solara.use_reactive(None)
    overlay_message: solara.Reactive[str | None] = solara.use_reactive(None)

    work_name_error = solara.use_reactive("")

    solara.use_effect(lambda: works.set(list(storage.load_all())), [])

    def handle_overlay(func: Callable[P, T]) -> Callable[P, T]:
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            show_overlay.value = True

            try:
                return func(*args, **kwargs)
            finally:
                show_overlay.value = False
                overlay_progress.value = None
                overlay_message.value = None

        return wrapper

    @components.component
    def WorkCard(index: int, work: storage.WorkMetadata) -> None:
        is_delete_confirmation_open = solara.use_reactive(value=False)

        @handle_error(router=router)
        def delete() -> None:
            is_loading.value = True
            try:
                storage.delete(work["name"])
            except Exception:
                alert.error(
                    f"Something went wrong while deleting work '{work['name']}'."
                )
                logger.exception("")
                is_loading.value = False
                return

            works.value = [
                *works.value[:index],
                *works.value[index + 1 :],
            ]

            alert.success(f"Work '{work['name']}' deleted.")
            is_loading.value = False

        @handle_error(router=router)
        def on_delete() -> None:
            if len(work) == 0:
                delete()
                return

            is_delete_confirmation_open.value = True

        @handle_error(router=router)
        def archive() -> None:
            is_loading.value = True
            try:
                storage.archive(work["name"])
            except Exception:
                alert.error(
                    f"Something went wrong while archiving work '{work['name']}'."
                )
                logger.exception("")
                is_loading.value = False
                return

            alert.success(f"Work '{work['name']}' archived.")
            is_loading.value = False

        with solara.Card(title=work["name"]).meta(ref="work_card"):
            with solara.Column(style={"margin-bottom": "1rem !important"}).meta(
                ref="work_card_content"
            ):
                with solara.Row():
                    solara.Text("Number of Documents:", style={"font-weight": "bold"})
                    solara.Text(str(work["num_documents"])).meta(ref="num_documents")

                with solara.Row():
                    solara.Text("Updated At:", style={"font-weight": "bold"})
                    rv.Html(
                        tag="time",
                        attributes={"datetime": work["updated_at"].isoformat()},
                        children=[
                            work["updated_at"]
                            .strftime(
                                f"%a, %b {to_ordinal(work['updated_at'].day)},"
                                " %Y, %I:%M%p"
                            )
                            .replace(" 0", " ")
                        ],
                    ).meta(ref="updated_at")

            with solara.Row(justify="space-between").meta(ref="work_card_actions"):

                def go() -> None:
                    is_loading.value = True
                    router.push(f"/work/{work['name']}")

                solara.Button(
                    "Go",
                    color=Color.primary,
                    disabled=is_loading.value
                    or (
                        work["num_documents"] > 0
                        and is_encrypting() ^ work["is_encrypted"]
                    ),
                    outlined=True,
                    on_click=go,
                )

                with solara.Row():
                    solara.Button(
                        "Archive",
                        color="info",
                        disabled=is_loading.value,
                        on_click=archive,
                        outlined=True,
                    ).meta(ref="archive_button")
                    solara.Button(
                        "Delete",
                        color="error",
                        disabled=is_loading.value,
                        on_click=on_delete,
                        outlined=True,
                    ).meta(ref="delete_button")

        components.ConfirmationDialog(
            is_delete_confirmation_open,
            content=f"Are you sure you want to delete work '{work['name']}'?",
            is_cancel_disabled=is_loading.value,
            ok=solara.Button(
                "Delete",
                color="error",
                disabled=is_loading.value,
                loading=is_loading.value,
                on_click=delete,
            ),  # pyright: ignore[reportArgumentType]
        ).meta(ref="delete_confirmation_dialog")

    @components.component
    def WorkContainer() -> None:
        @handle_error(router=router)
        def key(work: storage.WorkMetadata) -> str | int | datetime:
            match sort_by.value:
                case 0:
                    return work["name"]
                case 1:
                    return work["num_documents"]
                case _:
                    return work["updated_at"]

        works.value = sorted(
            works.value,
            key=key,
            reverse=is_descending.value,
        )

        with solara.GridFixed():
            for i, work in enumerate(works.value):
                if search_query.value not in work["name"]:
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
        try:
            name = kroll.collect_inbound_data()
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
            f"Created a work '{name}' with collected prescriptions from Kroll."
        )
        router.push(f"/work/{name}")

    @handle_error(router=router)
    @handle_overlay
    def scan() -> None:  # noqa: C901
        work = storage.create(
            "Scanned_" + datetime.now().astimezone().strftime("%Y%m%d%H%M%S")
        )

        overlay_message.value = "Scanning the 1st document..."
        count = 0

        try:
            for i, doc in enumerate(scanner.scan()):
                data_name = f"scanned_{get_random_string(5)}.jpg"
                doc_data = doc.data()

                doc.save(storage.get_scanned_storage_path() / data_name)

                file = File(
                    name=data_name,
                    size=len(doc_data),
                    type_="image/jpeg",
                    data=doc_data,
                )

                failed = True

                overlay_message.value = (
                    "Extracting the prescription from the "
                    f"{to_ordinal(i + 1)} document..."
                )

                try:
                    p = prescription.extract(file, work_name=work["name"])
                except UnauthorizedError:
                    Token().logout()
                    alert.error("Your login session has expired. Please sign in again.")
                    router.push(SIGN_IN_URL)
                except RateLimitError:
                    alert.error(
                        "You have reached your daily limit for the "
                        f"prescription '{data_name}'. "
                        "Please try again tomorrow."
                    )
                except PrescriptionError as e:
                    alert.error(
                        f"Failed to extract the prescription '{data_name}': {e}"
                    )
                except Exception:
                    alert.error(
                        f"Something went wrong for the prescription '{data_name}'. "
                    )
                    logger.exception("")
                else:
                    failed = False

                if failed:
                    p = prescription.get_empty(file, work_name=work["name"])

                p.to_data(work_name=work["name"]).save()  # pyright: ignore[reportPossiblyUnboundVariable]
                count += 1

                overlay_message.value = f"Scanning the {to_ordinal(i + 2)} document..."
        except ScannerNotFoundError:
            alert.error("Could not find a connected scanner.")
            storage.delete(work["name"])
            return
        except PaperJammedError:
            alert.error(
                "The paper in the scanner is jammed. "
                "Please clean it before trying again."
            )
        except Exception:
            alert.error("Something went wrong while scanning prescriptions.")
            logger.exception("")

        works.value = list(storage.load_all())
        alert.success(
            f"Created a work '{work['name']}' with {count} scanned prescriptions."
        )

        router.push(f"/work/{work['name']}")

    with solara.Column(style={"height": "100%", "width": "100%"}):
        if show_overlay.value:
            components.ProgressOverlay(
                progress=overlay_progress.value, message=overlay_message.value
            )

        with solara.Row(justify="space-between", style={"align-items": "center"}).meta(
            ref="toolbar"
        ):
            rv.TextField(
                label="Search",
                prepend_inner_icon="mdi-magnify",
                color=Color.primary,
                disabled=is_loading.value,
                v_model=search_query.value,
                on_v_model=search_query.set,
            )

            with solara.Row(style={"align-items": "center"}):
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

                rv.use_event(
                    switch,
                    "change",
                    lambda *args: is_descending.set(cast("bool", args[2])),  # pyright: ignore[reportUnknownLambdaType]
                )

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
            with components.Tooltip("Scan prescriptions from the connected scanner"):
                solara.Button(
                    "Scan Prescriptions",
                    disabled=is_loading.value or show_overlay.value,
                    loading=show_overlay.value,
                    on_click=lambda: scan(),
                ).meta(ref="scan_button")
            with components.Tooltip("Load inbound prescriptions from Kroll"):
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

        def on_work_name_change(value: str) -> None:
            work_name.value = value.strip()
            if len(work_name.value) == 0:
                work_name_error.value = "Work Name cannot be empty."
            elif storage.has(work_name.value):
                work_name_error.value = f"Work '{work_name.value}' already exists."
            else:
                work_name_error.value = ""

        with components.Dialog(
            is_input_dialog_open,
            title="Add Work",
            action_buttons=[
                solara.Button(
                    "Cancel",
                    disabled=is_loading.value,
                    on_click=lambda: work_name.set(""),
                ),
                solara.Button(
                    "Add",
                    color=Color.primary,
                    disabled=is_loading.value
                    or len(work_name.value.strip()) == 0
                    or len(work_name_error.value) > 0,
                    loading=is_loading.value,
                    on_click=create,
                    style={"color": "white"},
                ),
            ],  # pyright: ignore[reportArgumentType]
            is_persistent=len(work_name.value.strip()) > 0,
        ).meta(ref="add_work_dialog"):
            solara.InputText(
                "Work Name",
                value=work_name.value,
                on_value=on_work_name_change,
                disabled=is_loading.value,
                error=work_name_error.value,
                continuous_update=True,
            ).meta(ref="add_work_text_field")
