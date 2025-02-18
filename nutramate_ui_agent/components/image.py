"""Image component."""

import base64
from pathlib import Path

import solara


@solara.component
def Image(path: str | Path, style: dict[str, str] | None = None) -> None:
    """Image component.

    :param path: Path to the image
    :param style: CSS styles to apply
    """
    path = Path(path)
    with path.open("rb") as f:
        value = base64.b64encode(f.read()).decode()

    solara.HTML("img", style=style, attributes={
        "src": f"data:image/{path.suffix};base64,{value}"}
    )
