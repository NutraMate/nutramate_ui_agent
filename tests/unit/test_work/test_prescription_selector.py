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
from tests.unit import get_patch_target

WORK_NAME = "test"
NUM_DATA = 3


@pytest.fixture
def rc() -> Iterable[_RenderContext]:
    """Fixture that runs for each test case."""
    w = storage.create(WORK_NAME)
    work.value = w.replace(data=storage.create_mock_data(WORK_NAME, NUM_DATA))
    work.value.save()

    _init(WORK_NAME)

    yield _render()

    storage.clear()


def _render() -> _RenderContext:
    return solara.render(PrescriptionSelector())[1]


def test_prev_button(rc: _RenderContext) -> None:
    """Test previous button when required fields are filled."""
    button = rc.find(v.Btn).widgets[0]

    with patch(get_patch_target(storage.Data.are_required_filled)) as mock_method:
        for i in range(1, NUM_DATA):
            _navigate(0)
            assert button.disabled, (
                "Previous button should be disabled for the first item"
            )

            mock_method.return_value = False
            _navigate(i)
            assert button.disabled, (
                "Previous button should be disabled when required fields are not filled"
            )

        for i in range(1, NUM_DATA):
            mock_method.return_value = True
            _navigate(i)
            mock_method.assert_called()

            assert not button.disabled, (
                f"Previous button should be enabled for the item {i} "
                f"with the number of items: {NUM_DATA} "
                "when required fields are filled"
            )


def test_next_button(rc: _RenderContext) -> None:
    """Test next button."""
    button = rc.find(v.Btn).widgets[1]

    with patch(get_patch_target(storage.Data.are_required_filled)) as mock_method:
        mock_method.return_value = True
        _navigate(NUM_DATA - 1)
        assert button.disabled, "Next button should be disabled for the last item"

        for i in range(NUM_DATA - 1):
            mock_method.return_value = False
            _navigate(i)
            assert button.disabled, (
                "Next button should be disabled when required fields are not filled"
            )

        for i in range(NUM_DATA - 1):
            mock_method.return_value = True
            _navigate(i)
            mock_method.assert_called()

            assert not button.disabled, (
                f"Next button should be enabled for the item {i} "
                f"with the number of items: {NUM_DATA} "
                "when required fields are filled"
            )


def test_select(rc: _RenderContext) -> None:
    """Test selecting a prescription."""
    work.value = work.value.replace(data=storage.create_mock_data(WORK_NAME, NUM_DATA))

    select = rc.find(v.Select).widget
    assert len(select.items) == NUM_DATA, f"Should have {NUM_DATA} items"
