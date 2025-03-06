"""Pages to manage all prescriptions."""

import solara

import components
from api import storage
from utils import to_ordinal
from utils.themes import Style


@solara.component
def Page() -> None:
    """Page to manage all prescriptions."""
    works: solara.Reactive[list[storage.Work]] = solara.use_reactive([])
    work_name = solara.use_reactive("")

    solara.use_effect(lambda: works.set(list(storage.load_all())), [])

    def on_create() -> None:
        work = storage.create(work_name.value)
        works.value = [
            *works.value,
            work,
        ]
        work_name.value = ""

    with solara.Row(
        gap=Style.gap,
        style={
            "width": "100%",
            "height": "100%",
        },
    ):
        with components.Section():
            solara.Button("Add Work", on_click=on_create)
            with solara.Div():
                components.InputText(
                    "Work Name", on_value=lambda value: work_name.set(value)
                )

        with (
            components.Section(),
            components.DataTable(headers=["Name", "Number of Documents", "Updated At"]),
        ):
            for work in works.value:
                with components.DataTableRow():
                    with solara.Link(f"form/{work.name}"):
                        solara.Button(work.name)

                    solara.Text(str(len(work.data)))
                    solara.Text(
                        work.updated_at.strftime(
                            f"%a %b {to_ordinal(work.updated_at.day)}, %Y, %I:%M%p"
                        ).replace(" 0", " ")
                    )
