"""Test the form page."""

import pytest
import solara
from nutramate_ui_agent.pages import work
from reacton.core import _RenderContext


@pytest.fixture
def rc() -> _RenderContext:
    """Fixture to render the index page before each test."""
    return solara.render(work.Page())[1]


def test_viewer(rc: _RenderContext) -> None:
    """Test the index page."""
    viewer = rc.find(meta_ref="viewer").widget
    assert not viewer.is_loading
