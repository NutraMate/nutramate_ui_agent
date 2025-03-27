"""Test the index page."""

import random
import secrets
import string
from collections.abc import Iterable
from typing import cast

import dateutil.parser
import ipyvuetify as v
import pytest
import solara
from ipyvuetify.generated.Card import Card
from ipyvuetify.generated.Sheet import Sheet
from reacton.core import _RenderContext
from reacton.find import Finder

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.components import inputs
from nutramate_ui_agent.pages.a_index import Page, is_descending, search_query, sort_by


@pytest.fixture
def rc() -> Iterable[_RenderContext]:
    """Fixture to render the header before each test."""
    storage.clear()

    yield _render()

    storage.clear()


def _render() -> _RenderContext:
    search_query.value = ""
    sort_by.value = 0
    is_descending.value = False

    return solara.render(Page())[1]


def _create_works(names: list[str], data_len: int | None = None) -> list[storage.Work]:
    data_lens = [
        data_len if data_len is not None else secrets.randbelow(10) + 1
        for _ in range(len(names))
    ]

    works = []
    for i, work_name in enumerate(names):
        work = storage.Work(
            name=work_name,
            data=[
                storage.Data(
                    name=str(i),
                    work_name=work_name,
                    prescription_file=inputs.File(
                        name=str(j), data=b"invalid", size=5, type_="application/pdf"
                    ),
                    corrected_prescription_file=inputs.File(
                        name=storage.get_sample_path(work_name, data_name=str(j)).name,
                        data=b"invalid",
                        size=5,
                        type_="application/pdf",
                    ),
                )
                for j in range(data_lens[i])
            ],
        )

        work.save()
        assert storage.has(work_name), f"Work '{work_name}' not created"
        works.append(work)

    return works


def _get_toolbar(rc: _RenderContext) -> Finder[Sheet]:
    return cast("Finder[Sheet]", rc.find(Sheet, meta_ref="toolbar"))


def _get_work_cards(rc: _RenderContext) -> Finder[Card]:
    return cast("Finder[Card]", rc.find(Card, meta_ref="work_card"))


def test_work_card(rc: _RenderContext) -> None:
    """Test the work card."""
    work_name = "test"
    storage.create(work_name)

    rc = _render()

    work_card = _get_work_cards(rc)
    assert len(work_card.widgets) == 1

    title = work_card.find(v.CardTitle).widgets[0]
    assert title.children[0] == work_name


def test_add_work_dialog(rc: _RenderContext) -> None:
    """Test opening and closing dialog for adding work."""
    open_button = rc.find(v.Btn, meta_ref="add_work_button").widget
    dialog_finder = rc.find(v.Dialog, meta_ref="add_work_dialog")
    dialog = dialog_finder.widget
    text_field = dialog_finder.find(v.TextField).widget
    cancel_button, ok_button = dialog_finder.find(v.Btn).widgets

    work_name = "test"

    assert not dialog.v_model
    open_button.click()
    assert dialog.v_model, "Dialog should be open after clicking open button"

    text_field.v_model = work_name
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

    text_field.v_model = work_name

    ok_button.click()
    assert not dialog.v_model, "Dialog should be closed after clicking OK button"
    assert storage.has(work_name), "Work should be created after clicking OK button"

    dialog.v_model = True
    text_field.v_model = work_name
    assert ok_button.disabled, "OK button should be disabled when work already exists"

    dialog.v_model = True
    cancel_button.click()
    assert not dialog.v_model, "Dialog should be closed after clicking Cancel button"

    dialog.v_model = True
    text_field.v_model = work_name
    cancel_button.click()
    assert not dialog.v_model, "Dialog should be closed after clicking Cancel button"
    assert len(text_field.v_model) == 0, (
        "Text field should be cleared after clicking Cancel button"
    )


def test_search(rc: _RenderContext) -> None:
    """Test searching for a work."""
    for work_name in "test", "test2", "hello", "world":
        storage.create(work_name)

    rc = _render()

    search_field = _get_toolbar(rc).find(v.TextField).widget

    search_field.v_model = "t"
    assert len(_get_work_cards(rc).widgets) == 2

    search_field.v_model = "test"
    assert len(_get_work_cards(rc).widgets) == 2

    search_field.v_model = "test2"
    assert len(_get_work_cards(rc).widgets) == 1

    search_field.v_model = "hello"
    assert len(_get_work_cards(rc).widgets) == 1

    search_field.v_model = "l"
    assert len(_get_work_cards(rc).widgets) == 2


def test_sort_by_name(rc: _RenderContext) -> None:
    """Test sorting works by name."""
    work_names = list(string.ascii_lowercase[:5])
    for work_name in random.sample(work_names, len(work_names)):
        storage.create(work_name)

    rc = _render()

    sort_by.value = 0

    card_finder = _get_work_cards(rc)
    assert len(card_finder.widgets) == len(work_names)

    for i, work_name in enumerate(work_names):
        card_title = card_finder.find(v.CardTitle).widgets[i]
        assert card_title.children[0] == work_name


def test_sort_by_num_documents(rc: _RenderContext) -> None:
    """Test sorting works by number of documents."""
    work_names = list(string.ascii_lowercase[:5])
    _create_works(work_names)

    rc = _render()

    sort_by.value = 1

    num_documents = [
        int(
            _get_work_cards(rc)
            .find(v.Html, meta_ref="num_documents")
            .widgets[i]
            .children[0]
        )
        for i in range(len(work_names))
    ]

    assert sorted(num_documents) == num_documents


def test_sort_by_updated_at(rc: _RenderContext) -> None:
    """Test sorting works by date."""
    work_names = list(string.ascii_lowercase[:5])
    _create_works(work_names)

    rc = _render()

    sort_by.value = 2

    dates = [
        dateutil.parser.parse(
            _get_work_cards(rc)
            .find(v.Html, meta_ref="updated_at")
            .widgets[i]
            .attributes["datetime"]
        )
        for i in range(len(work_names))
    ]

    assert sorted(dates) == dates


def test_descending(rc: _RenderContext) -> None:
    """Test sorting works in descending order."""
    work_names = list(string.ascii_lowercase[:5])
    _create_works(work_names)

    rc = _render()

    sort_by.value = 0
    is_descending.value = True

    card_finder = _get_work_cards(rc)
    for i, work_name in enumerate(reversed(work_names)):
        card_title = card_finder.find(v.CardTitle).widgets[i]
        assert card_title.children[0] == work_name, (
            "Works should be sorted in descending order"
        )


def test_delete_no_data(rc: _RenderContext) -> None:
    """Test deleting a work with no data."""
    work_name = "test"
    storage.create(work_name)

    rc = _render()

    dialog = rc.find(v.Dialog, meta_ref="delete_confirmation_dialog").widget
    delete_button = _get_work_cards(rc).find(v.Btn, meta_ref="delete_button").widget
    delete_button.click()

    assert not dialog.v_model, (
        "No confirmation dialog should be shown when deleting a work with no data"
    )
    assert not storage.has(work_name), (
        "Work should be deleted after clicking delete button"
    )


def test_delete_with_data(rc: _RenderContext) -> None:
    """Test deleting a work with data."""
    work_name = "test"
    for data_len in range(1, 5):
        _create_works([work_name], data_len)

        rc = _render()

        card_finder = _get_work_cards(rc)
        card_finder.assert_single()

        dialog_finder = rc.find(v.Dialog, meta_ref="delete_confirmation_dialog")
        dialog = dialog_finder.widget
        cancel_button, ok_button = dialog_finder.find(v.Btn).widgets

        delete_button = card_finder.find(v.Btn, meta_ref="delete_button").widget
        delete_button.click()

        assert dialog.v_model, (
            "Confirmation dialog should be shown when deleting a work with data"
        )
        assert storage.has(work_name), (
            "Work should not be deleted before clicking ok button"
        )

        cancel_button.click()
        assert storage.has(work_name), (
            "Work should not be deleted when clicking cancel button"
        )

        dialog.v_model = True

        ok_button.click()
        assert not storage.has(work_name), (
            "Work should be deleted when clicking ok button"
        )
