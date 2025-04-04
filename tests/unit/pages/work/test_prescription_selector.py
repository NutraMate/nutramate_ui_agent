"""Test the PrescriptionSelector component of the work page."""

from collections.abc import Iterable
from typing import cast
from unittest.mock import patch

import pytest
import solara
from ipyvuetify.generated.Btn import Btn
from ipyvuetify.generated.Select import Select
from reacton.core import _RenderContext

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.pages.work import (
    PrescriptionSelector,
    _can_navigate,
    _init,
    _navigate,
    field_data,
    field_medicines,
    work,
)
from tests.unit.pages import get_patch_target

WORK_NAME = "test"
NUM_DATA = 3


@pytest.fixture
def rc() -> Iterable[_RenderContext]:
    """Fixture that runs for each test case."""
    storage.clear()

    w = storage.create(WORK_NAME)
    work.value = w.replace(data=storage.create_mock_data(WORK_NAME, NUM_DATA))
    work.value.save()

    _init(WORK_NAME)

    yield _render()

    storage.clear()


def _render() -> _RenderContext:
    return solara.render(PrescriptionSelector())[1]


def _get_prev_button(rc: _RenderContext) -> Btn:
    return cast("Btn", rc.find(Btn).widgets[0])


def _get_select(rc: _RenderContext) -> Select:
    return cast("Select", rc.find(Select).widgets[0])


def _get_next_button(rc: _RenderContext) -> Btn:
    return cast("Btn", rc.find(Btn).widgets[1])


def test_prev_button_first_item(rc: _RenderContext) -> None:
    """Test previous button for the first item."""
    with patch(get_patch_target(_can_navigate), return_value=True):
        rc = _render()

        _navigate(0)
        assert _get_prev_button(rc).disabled, (
            "Previous button should be disabled for the first item"
        )


def test_prev_button_required_unfilled(rc: _RenderContext) -> None:
    """Test previous button when required fields are not filled."""
    with patch(get_patch_target(storage.Data.are_required_filled), return_value=False):
        rc = _render()

        for i in range(1, NUM_DATA):
            _navigate(i)
            assert _get_prev_button(rc).disabled, (
                f"Previous button should be disabled for index {i} "
                f"with the number of items {NUM_DATA} "
                "when required fields are not filled"
            )


def test_prev_button_required_filled(rc: _RenderContext) -> None:
    """Test previous button when required fields are filled."""
    button = _get_prev_button(rc)

    with patch(get_patch_target(storage.Data.are_required_filled), return_value=True):
        rc = _render()

        for i in range(1, NUM_DATA):
            _navigate(i)

            assert not button.disabled, (
                f"Previous button should be enabled for the index {i} "
                f"with the number of items {NUM_DATA} "
                "when required fields are filled"
            )


def test_prev_button_no_medicines(rc: _RenderContext) -> None:
    """Test previous button when there are no medicines."""
    button = _get_prev_button(rc)

    with patch(get_patch_target(storage.Data.are_required_filled), return_value=True):
        rc = _render()

        _navigate(1)

        field_medicines.value = []
        assert not button.disabled, (
            "Previous button should be enabled when there are no medicines"
        )


def test_prev_button_unchecked_medicines(rc: _RenderContext) -> None:
    """Test previous button when there are unchecked medicines."""
    with patch(get_patch_target(storage.Data.are_required_filled), return_value=True):
        rc = _render()

        for i in range(1, 3):
            field_medicines.value = [storage.Medicine() for _ in range(i)]
            assert _get_prev_button(rc).disabled, (
                "Previous button should be disabled for the item "
                "when all medicines are unchecked"
            )

        field_medicines.value = [storage.Medicine(is_seen=i != 0) for i in range(3)]
        assert _get_prev_button(rc).disabled, (
            "Previous button should be disabled when at least one medicine is unchecked"
        )


def test_prev_button_clicked(rc: _RenderContext) -> None:
    """Test if clicking previous button navigates to the previous item."""
    _navigate(0)
    prev_field_data = field_data.value
    button = _get_prev_button(rc)

    button.click()

    assert field_data.value == prev_field_data, (
        "Clicking previous button from the first item should be no operation"
    )

    for i in range(1, NUM_DATA):
        _navigate(i)
        prev_field_data = field_data.value

        button.click()

        assert field_data.value != prev_field_data, (
            f"Clicking previous button from the index {i} "
            "should navigate to the previous item"
        )


def test_next_button_last_item(rc: _RenderContext) -> None:
    """Test next button for the last item."""
    with patch(get_patch_target(_can_navigate), return_value=True):
        rc = _render()

        _navigate(NUM_DATA - 1)
        assert _get_next_button(rc).disabled, (
            "Next button should be disabled for the last item"
        )


def test_next_button_required_unfilled(rc: _RenderContext) -> None:
    """Test next button when required fields are not filled."""
    with patch(get_patch_target(storage.Data.are_required_filled), return_value=False):
        rc = _render()

        for i in range(NUM_DATA - 1):
            _navigate(i)
            assert _get_next_button(rc).disabled, (
                f"Next button should be disabled for the index {i} "
                f"with the number of items {NUM_DATA} "
                "when required fields are not filled"
            )


def test_next_button_required_filled(rc: _RenderContext) -> None:
    """Test next button when required fields are filled."""
    with patch(get_patch_target(storage.Data.are_required_filled), return_value=True):
        rc = _render()

        for i in range(NUM_DATA - 1):
            _navigate(i)
            assert not _get_next_button(rc).disabled, (
                f"Next button should be enabled for the index {i} "
                f"with the number of items {NUM_DATA} "
                "when required fields are filled"
            )


def test_next_button_no_medicines(rc: _RenderContext) -> None:
    """Test next button when there are no medicines."""
    with patch(get_patch_target(storage.Data.are_required_filled), return_value=True):
        rc = _render()

        field_medicines.value = []
        assert not _get_next_button(rc).disabled, (
            "Next button should be enabled when there are no medicines"
        )


def test_next_button_unchecked_medicines(rc: _RenderContext) -> None:
    """Test next button when there are unchecked medicines."""
    with patch(get_patch_target(storage.Data.are_required_filled), return_value=True):
        rc = _render()

        for i in range(1, 3):
            field_medicines.value = [storage.Medicine() for _ in range(i)]
            assert _get_next_button(rc).disabled, (
                "Next button should be disabled when all medicines are unchecked"
            )

        field_medicines.value = [storage.Medicine(is_seen=i != 0) for i in range(3)]
        assert _get_next_button(rc).disabled, (
            "Next button should be disabled when at least one medicine is unchecked"
        )


def test_next_button_clicked(rc: _RenderContext) -> None:
    """Test if clicking next button navigates to the next item."""
    button = _get_next_button(rc)

    _navigate(NUM_DATA - 1)
    next_field_data = field_data.value

    button.click()

    assert field_data.value == next_field_data, (
        "Clicking next button from the last item should be no operation"
    )

    for i in range(NUM_DATA - 1):
        _navigate(i)
        next_field_data = field_data.value

        button.click()

        assert field_data.value != next_field_data, (
            f"Clicking next button from the index {i} should navigate to the next item"
        )


def test_select_required_unfilled(rc: _RenderContext) -> None:
    """Test select when required fields are not filled."""
    with patch(get_patch_target(storage.Data.are_required_filled), return_value=False):
        rc = _render()

        assert _get_select(rc).disabled, (
            "Select should be disabled when required fields are not filled"
        )

        for i in range(4):
            field_medicines.value = [storage.Medicine() for _ in range(i)]
            assert _get_select(rc).disabled, (
                "Select should be disabled with unfilled required fields "
                f"and {i} unchecked medicines"
            )

            field_medicines.value = [storage.Medicine(is_seen=True) for _ in range(i)]
            assert _get_select(rc).disabled, (
                "Select should be disabled with unfilled required fields "
                "and checked medicines"
            )


def test_select_required_filled(rc: _RenderContext) -> None:
    """Test select when required fields are filled."""
    with patch(get_patch_target(storage.Data.are_required_filled), return_value=True):
        rc = _render()

        assert not _get_select(rc).disabled, (
            "Select should be enabled when required fields are filled"
        )


def test_select_status_indicator(rc: _RenderContext) -> None:
    """Test the status indicator of the select."""
    field_data.value = field_data.value.replace(is_seen=False)

    select = _get_select(rc)
    default_bg_color = select.background_color
    default_text: str = select.v_model["title"]

    field_data.value = field_data.value.replace(is_seen=True)

    seen_color = select.background_color
    seen_text: str = select.v_model["title"]

    assert seen_color != default_bg_color, (
        "Background color should be different than default "
        "when the prescription is seen"
    )

    assert seen_text != default_text, (
        "Text should be different than default when the prescription is seen"
    )

    with patch(get_patch_target(storage.Data.is_sent_successfully), return_value=True):
        rc = _render()

        select = _get_select(rc)

        success_bg_color = select.background_color
        success_text: str = select.v_model["title"]

        assert success_bg_color != default_bg_color, (
            "Background color should be different than default "
            "when data is sent successfully"
        )

        assert success_bg_color != seen_color, (
            "Background color should be different for seen prescription "
            "when data is sent successfully"
        )

        assert success_text != default_text, (
            "Text should be different than default when data is sent successfully"
        )

        assert success_text != seen_text, (
            "Text should be different for seen prescription "
            "when data is sent successfully"
        )

    with patch(
        get_patch_target(storage.Data.is_sent_unsuccessfully), return_value=True
    ):
        rc = _render()

        select = _get_select(rc)
        error_bg_color = select.background_color
        error_text: str = select.v_model["title"]

        assert error_bg_color != default_bg_color, (
            "Background color should be different than default "
            "when data is sent unsuccessfully"
        )

        assert error_bg_color != seen_color, (
            "Background color should be different for seen prescription "
            "when data is sent unsuccessfully"
        )

        assert error_bg_color != success_bg_color, (
            "Background color should be different than success "
            "when data is sent unsuccessfully"
        )

        assert error_text != default_text, (
            "Text should be different than default when data is sent unsuccessfully"
        )

        assert error_text != seen_text, (
            "Text should be different for seen prescription "
            "when data is sent unsuccessfully"
        )

        assert error_text != success_text, (
            "Text should be different than success when data is sent unsuccessfully"
        )


def test_select_realtime_update(rc: _RenderContext) -> None:
    """Test if the value of the selected item updates as patient name updates."""
    prev_value = _get_select(rc).v_model["title"]

    new_patient = field_data.value.patient.replace(first_name="New Patient First Name")
    field_data.value = field_data.value.replace(patient=new_patient)

    assert _get_select(rc).v_model["title"] != prev_value, (
        "Value of selected item should update as patient name updates"
    )
