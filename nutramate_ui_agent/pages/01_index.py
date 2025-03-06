"""Pages to manage all prescriptions."""

from datetime import datetime

import solara
import solara.lab
from reacton import ipyvuetify as rv

from api import storage
from utils import to_ordinal
from utils.themes import Color, Style


@solara.component
def Page() -> None:  # noqa: PLR0915
    """Page to manage all prescriptions."""
    headers = ["Name", "Number of Documents", "Updated At"]

    works: solara.Reactive[list[storage.Work]] = solara.use_reactive([])
    work_name = solara.use_reactive("")
    search_query = solara.use_reactive("")
    sort_by = solara.use_reactive(0)
    is_descending = solara.use_reactive(value=False)

    is_input_dialog_open = solara.use_reactive(value=False)

    solara.use_effect(lambda: works.set(list(storage.load_all())), [])

    @solara.component
    def WorkContainer() -> None:
        if sort_by.value is not None:

            def key(work: storage.Work) -> str | int | datetime:
                if sort_by.value == 0:
                    return work.name
                if sort_by.value == 1:
                    return len(work.data)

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

                with solara.Card(title=work.name, margin=0):
                    with solara.Column(style={"margin-bottom": "1rem !important"}):
                        with solara.Row():
                            solara.Text("Number of Documents:")
                            solara.Text(str(len(work.data)))

                        with solara.Row():
                            solara.Text("Updated At:")
                            rv.Html(
                                tag="time",
                                attributes={"datetime": work.updated_at.isoformat()},
                                children=[
                                    work.updated_at.strftime(
                                        "%a, %b "
                                        f"{to_ordinal(work.updated_at.day)}, "
                                        "%Y, %I:%M%p"
                                    ).replace(" 0", " ")
                                ],
                            )

                    with solara.Row(justify="space-between"):
                        with solara.Link(f"/form/{work.name}"):
                            solara.Button(
                                f"Go to {work.name}", color=Color.primary, outlined=True
                            )

                        def on_delete(i: int = i, work: storage.Work = work) -> None:
                            works.value = [
                                *works.value[:i],
                                *works.value[i + 1 :],
                            ]
                            work.delete()

                        solara.Button(
                            "Delete", color="error", on_click=on_delete, outlined=True
                        )

    def on_create() -> None:
        work = storage.create(work_name.value.strip())
        works.value = [
            *works.value,
            work,
        ]
        work_name.value = ""

    with solara.Column(style={"height": "100%", "width": "100%"}):
        with solara.Row(justify="space-between"):
            rv.TextField(
                label="Search",
                prepend_inner_icon="mdi-magnify",
                color=Color.primary,
                v_model=search_query.value,
                on_v_model=search_query.set,
            )

            with solara.Row():
                select = rv.Select(
                    label="Sort By",
                    color=Color.primary,
                    value={"title": headers[sort_by.value], "value": sort_by.value},
                    items=[{"title": h, "value": i} for i, h in enumerate(headers)],
                    item_text="title",
                    item_value="value",
                    hide_details=True,
                )

                rv.use_event(select, "change", lambda *args: sort_by.set(args[2]))

                switch = rv.Switch(
                    label="Descending",
                    value=is_descending.value,
                    color=Color.primary,
                )

                rv.use_event(switch, "change", lambda *args: is_descending.set(args[2]))

        rv.Divider()

        with solara.Column(
            style={
                "margin": f"{Style.gap} 0 !important",
                "height": "100%",
            }
        ):
            if len(works.value) > 0:
                WorkContainer()
            else:
                solara.Text("No works found")

        rv.Divider()

        with solara.Row(justify="space-between"):
            rv.Pagination(length=10)
            solara.Button(
                "Add Work",
                on_click=lambda: is_input_dialog_open.set(True),
                color=Color.primary,
                style={"color": "white"},
            )

        with solara.lab.ConfirmationDialog(
            is_input_dialog_open,
            title="Add Work",
            ok=solara.Button(
                "Add",
                color=Color.primary,
                disabled=len(work_name.value.strip()) == 0,
                on_click=on_create,
                style={"color": "white"},
            ),
            on_ok=on_create,
            persistent=len(work_name.value.strip()) > 0,
        ):
            solara.InputText(
                "Work Name",
                on_value=work_name.set,
                continuous_update=True,
            )
