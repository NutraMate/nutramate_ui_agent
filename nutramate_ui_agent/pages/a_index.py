"""Pages to manage all prescriptions."""

import logging
from datetime import datetime

import solara
import solara.lab
from reacton import ipyvuetify as rv

import components
from api import kroll, storage
from api.exceptions import KrollError
from utils import alert, to_ordinal
from utils.themes import Color

__all__ = [
    "Page",
]

logger = logging.getLogger(__name__)

search_query = solara.reactive("")
sort_by = solara.reactive(0)
is_descending = solara.reactive(value=False)


@components.component
def Page() -> None:  # noqa: C901, PLR0915
    """Page to manage all prescriptions."""
    headers = ["Name", "Number of Documents", "Updated At"]

    works: solara.Reactive[list[storage.Work]] = solara.use_reactive(
        list(storage.load_all())
    )
    work_name = solara.use_reactive("")

    is_input_dialog_open = solara.use_reactive(value=False)
    is_delete_confirmation_open = solara.use_reactive(value=False)

    is_loading = solara.use_reactive(value=False)
    is_collecting = solara.use_reactive(value=False)
    work_name_error = solara.use_reactive("")

    @components.component
    def WorkCard(index: int, work: storage.Work) -> None:
        with solara.Card(title=work.name).meta(ref="work_card"):
            with solara.Column(style={"margin-bottom": "1rem !important"}).meta(
                ref="work_card_content"
            ):
                with solara.Row():
                    solara.Text("Number of Documents:", style={"font-weight": "bold"})
                    solara.Text(str(len(work.data))).meta(ref="num_documents")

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

                def delete() -> None:
                    is_loading.value = True
                    try:
                        work.delete()
                    except Exception:
                        alert.error(
                            f"Something went wrong while deleting work '{work.name}'."
                        )
                        logger.exception("")
                        is_loading.value = False
                        return

                    works.value = [
                        *works.value[:index],
                        *works.value[index + 1 :],
                    ]

                    alert.success(f"Work '{work.name}' deleted.")
                    is_loading.value = False

                def on_delete() -> None:
                    if len(work.data) == 0:
                        delete()
                        return

                    is_delete_confirmation_open.value = True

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
                )

    @components.component
    def WorkContainer() -> None:
        if sort_by.value is not None:

            def key(work: storage.Work) -> str | int | datetime:
                match sort_by.value:
                    case 0:
                        return work.name
                    case 1:
                        return len(work.data)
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

    def on_create() -> None:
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

    def on_collect() -> None:
        is_loading.value = True
        is_collecting.value = True
        try:
            work = kroll.collect_inbound_data()
        except KrollError as e:
            alert.error(f"Could not collect prescriptions from Kroll: {e}")
            logger.exception("")
            is_loading.value = False
            is_collecting.value = False
            return
        except Exception:
            alert.error(
                "Something went wrong while collecting prescription from Kroll."
            )
            logger.exception("")
            is_loading.value = False
            is_collecting.value = False
            return

        works.value = [
            *works.value,
            work,
        ]

        alert.success(f"Created a work '{work.name}' with collected prescriptions.")
        is_loading.value = False
        is_collecting.value = False

    with solara.Column(style={"height": "100%", "width": "100%"}):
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
            with solara.Tooltip("Load inbound prescriptions from Kroll"):
                solara.Button(
                    "Load Inbound Prescriptions",
                    disabled=is_loading.value or is_collecting.value,
                    loading=is_collecting.value,
                    on_click=on_collect,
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
                on_click=on_create,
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
