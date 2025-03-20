"""Test the index page."""

from collections.abc import Iterable

import ipyvuetify as v
import pytest
import solara
from reacton.core import _RenderContext

from api import storage
from pages.a_index import Page

WORK_NAME = "test"


@pytest.fixture
def rc() -> Iterable[_RenderContext]:
    """Fixture to render the header before each test."""
    storage.clear()

    yield solara.render(Page())[1]

    storage.clear()


def _create_work(rc: _RenderContext, name: str) -> None:
    dialog_finder = rc.find(v.Dialog, meta_ref="add_work_dialog")
    text_field = dialog_finder.find(v.TextField).widget
    ok_button = dialog_finder.find(v.Btn, meta_ref="add_work_ok_button").widgets[1]

    text_field.v_model = name
    ok_button.click()
    text_field.v_model = ""


def _get_work_cards(rc: _RenderContext) -> list[v.Card]:
    return rc.find(v.Sheet, meta_ref="work_container").find(v.Card).widgets


def test_add_work_dialog(rc: _RenderContext) -> None:
    """Test opening and closing dialog for adding work."""
    open_button = rc.find(v.Btn, meta_ref="add_work_button").widget
    dialog_finder = rc.find(v.Dialog, meta_ref="add_work_dialog")
    dialog = dialog_finder.widget
    text_field = dialog_finder.find(v.TextField).widget
    cancel_button, ok_button = dialog_finder.find(v.Btn).widgets

    assert not dialog.v_model
    open_button.click()
    assert dialog.v_model, "Dialog should be open after clicking open button"

    text_field.v_model = WORK_NAME
    assert dialog.persistent, "Dialog should be persistent when text field is filled"
    assert not ok_button.disabled, (
        "OK button should be enabled when text field is filled"
    )

    for value in "", " ", "   ", "\n":
        dialog.v_model = True
        text_field.v_model = value
        assert not dialog.persistent, (
            "Dialog should not be persistent when text field is empty"
        )

        assert ok_button.disabled, (
            "OK button should be disabled when text field is empty"
        )

    text_field.v_model = WORK_NAME

    ok_button.click()
    assert not dialog.v_model, "Dialog should be closed after clicking OK button"
    assert storage.has(WORK_NAME), "Work should be created after clicking OK button"

    dialog.v_model = True
    text_field.v_model = WORK_NAME
    assert ok_button.disabled, "OK button should be disabled when work already exists"

    dialog.v_model = True
    cancel_button.click()
    assert not dialog.v_model, "Dialog should be closed after clicking Cancel button"

    dialog.v_model = True
    text_field.v_model = WORK_NAME
    cancel_button.click()
    assert not dialog.v_model, "Dialog should be closed after clicking Cancel button"
    assert len(text_field.v_model) == 0, (
        "Text field should be cleared after clicking Cancel button"
    )


def test_search(rc: _RenderContext) -> None:
    """Test searching for a work."""
    toolbar_finder = rc.find(v.Sheet, meta_ref="toolbar")
    search_field = toolbar_finder.find(v.TextField).widget

    for work_name in "test", "test2", "hello", "world":
        _create_work(rc, work_name)

    work_cards = _get_work_cards(rc)
    print(work_cards)

    assert False

    # search_field.v_model = "t"
    # assert len(_get_work_cards(rc)) == 2
