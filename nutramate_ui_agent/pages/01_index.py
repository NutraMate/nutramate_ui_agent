"""Pages to manage all prescriptions."""

import solara


@solara.component
def Page() -> None:
    """Page to manage all prescriptions."""
    router = solara.use_router()

    def on_click() -> None:
        router.push("/form")

    solara.Button("Go to Form", on_click=on_click)
