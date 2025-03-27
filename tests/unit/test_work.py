"""Test the work page."""

from collections.abc import Iterable

import pytest
import solara
from reacton.core import _RenderContext

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.pages.work import Page

WORK_NAME = "test"


@pytest.fixture
def rc() -> Iterable[_RenderContext]:
    """Fixture that runs for each test case."""
    storage.create(WORK_NAME)

    yield _render()

    storage.clear()


def _render() -> _RenderContext:
    return solara.render(Page(WORK_NAME))[1]


def test_viewer_no_data(rc: _RenderContext) -> None:
    """Test the viewer with no data."""
