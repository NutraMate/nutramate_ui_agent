"""Test the Header component."""

import ipyvuetify as v
import pytest
import solara
from reacton.core import _RenderContext

from nutramate_ui_agent.pages import Header


@pytest.fixture
def rc() -> _RenderContext:
    """Fixture to render the header before each test."""
    return solara.render(Header())[1]


def test_feedback_button(rc: _RenderContext) -> None:
    """Test the feedback button."""
    dialog = rc.find(v.Dialog).widget
    assert not dialog.v_model

    button = rc.find(v.Btn, meta_ref="feedback_button").widget
    assert not button.disabled

    button.click()
    assert dialog.v_model
