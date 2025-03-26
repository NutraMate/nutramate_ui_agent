"""Test the form page."""

from collections.abc import Iterable

import pytest
import solara
from reacton.core import _RenderContext

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.pages.work import Page


@pytest.fixture
def rc() -> Iterable[_RenderContext]:
    """Fixture to render the work page before each test."""
    work_name = "test"

    if not storage.has(work_name):
        work = storage.create(work_name)
    else:
        work = storage.load(work_name)

    yield solara.render(Page(work_name))[1]

    work.delete()


def test_viewer(rc: _RenderContext) -> None:
    """Test the render page."""
    viewer = rc.find(meta_ref="viewer").widget
    assert not viewer.is_loading
