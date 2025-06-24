"""Integration tests for Medicines component."""

from collections.abc import Iterable

import pytest
from reacton.core import _RenderContext

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.pages.work import (
    _get_medicines,
    _init,
    field_medicines,
    loaded_data,
)
from tests.helpers.work.medicines import (
    get_delete_menu_items,
    get_next_button,
    render,
)

WORK_NAME = "test"
NUM_DATA = 3
NUM_MEDICINES = 3


@pytest.fixture
def rc() -> Iterable[_RenderContext]:
    """Fixture that runs for each test case."""
    w = storage.create(WORK_NAME)
    loaded_data.value = w.replace(data=storage.create_mock_data(WORK_NAME, NUM_DATA))
    loaded_data.value.save()

    _init(WORK_NAME)
    field_medicines.value = [
        storage.Medicine(BrandName=str(i), Strength=str(i))
        for i in range(NUM_MEDICINES)
    ]

    yield render()

    storage.clear()


def test_medicine_delete_and_go_next(rc: _RenderContext) -> None:
    """Test if deleting a medicine and pressing next button doesn't duplicate
    an existing medicine.
    """
    mid_index = NUM_MEDICINES // 2

    target = get_delete_menu_items(rc)[mid_index]
    text = target.children[0]
    target.click()

    assert len(list(_get_medicines())) == NUM_MEDICINES - 1, (
        "Clicking a delete menu should decrease the number of medicines by 1"
    )

    assert text not in [m.name for m in _get_medicines()], (
        "The clicked menu should not be in the list of medicines"
    )

    get_next_button(rc).click()

    assert len(list(_get_medicines())) == NUM_MEDICINES - 1, (
        "Clicking next button should not increase the number of medicines back."
    )
