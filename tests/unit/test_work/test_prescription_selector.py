"""Test the work page."""

from collections.abc import Iterable
from unittest.mock import patch

import pytest
import solara
from ipyvuetify import generated as v
from reacton.core import _RenderContext

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.pages.work import (
    PrescriptionSelector,
    _init,
    _navigate,
    work,
)
from tests.unit import create_mock_works

WORK_NAME = "test"


@pytest.fixture
def rc() -> Iterable[_RenderContext]:
    """Fixture that runs for each test case."""
    storage.create(WORK_NAME)

    _init(WORK_NAME)

    yield _render()

    storage.clear()


def _render() -> _RenderContext:
    return solara.render(PrescriptionSelector())[1]


def test_prev_button(rc: _RenderContext) -> None:
    """Test previous button."""
    data_len = 3
    work.value = work.value.replace(data=storage.create_mock_data(WORK_NAME, data_len))

    prev_button = rc.find(v.Btn).widgets[0]
    _navigate(0)
    assert prev_button.disabled, "Previous button should be disabled for the first item"

    for i in range(1, data_len):
        _navigate(i)
        assert not prev_button.disabled, (
            f"Previous button should be enabled for the item {i}"
        )


@patch.object(storage.Data, "are_required_filled", return_value=True)
def test_next_button(rc: _RenderContext) -> None:
    """Test next button."""
    data_len = 3

    create_mock_works([WORK_NAME], data_len)[0].save()
    _init(WORK_NAME)

    next_button = rc.find(v.Btn).widgets[1]
    _navigate(data_len - 1)
    assert next_button.disabled, "Next button should be disabled for the last item"

    for i in range(data_len - 1):
        _navigate(i)
        assert not next_button.disabled, (
            f"Next button should be enabled for the item {i} "
            f"with the number of items: {data_len}"
        )


def test_select(rc: _RenderContext) -> None:
    """Test selecting a prescription."""
    data_len = 3
    work.value = work.value.replace(data=storage.create_mock_data(WORK_NAME, data_len))

    select = rc.find(v.Select).widget
    assert len(select.items) == data_len, f"Should have {data_len} items"
