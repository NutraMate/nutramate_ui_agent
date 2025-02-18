"""Test the index page."""

import pytest
import solara
from reacton.core import _RenderContext

from pages import index


@pytest.fixture
def rc() -> _RenderContext:
    """Fixture to render the index page before each test."""
    return solara.render(index.Page())[1]


def test_viewer(rc: _RenderContext) -> None:
    """Test the index page."""
    viewer = rc.find(meta_ref="viewer").widget
    assert not viewer.is_loading
