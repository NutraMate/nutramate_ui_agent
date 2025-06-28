"""Test the Controller component of the work page."""

from collections.abc import Iterable
from unittest.mock import patch

import pytest
import solara
from ipyvuetify import Btn, RadioGroup
from reacton.core import _RenderContext

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.pages.work import (
    Controller,
    _init,
    field_data,
    field_medicines,
    loaded_data,
)
from tests.unit.pages import get_patch_target

WORK_NAME = "test"
NUM_DATA = 3


@pytest.fixture
def rc() -> Iterable[_RenderContext]:
    """Fixture that runs for each test case."""
    storage.clear()

    w = storage.create(WORK_NAME)
    loaded_data.value = w.replace(data=storage.create_mock_data(WORK_NAME, NUM_DATA))
    loaded_data.value.save()

    _init(WORK_NAME)

    yield _render()

    storage.clear()


def _render() -> _RenderContext:
    return solara.render(Controller())[1]


def _get_radio_group(rc: _RenderContext) -> RadioGroup:
    return rc.find(RadioGroup, meta_ref="controller_radio_group").widget


def _get_submit_button(rc: _RenderContext) -> Btn:
    return rc.find(Btn, meta_ref="controller_submit_button").widget


def _get_submit_not_sent_button(rc: _RenderContext) -> Btn:
    return rc.find(Btn, meta_ref="controller_submit_not_sent_button").widget


def _get_submit_failed_button(rc: _RenderContext) -> Btn:
    return rc.find(Btn, meta_ref="controller_submit_failed_button").widget


def _get_submit_all_button(rc: _RenderContext) -> Btn:
    return rc.find(cls=Btn, meta_ref="controller_submit_all_button").widget


def _update_is_seen(*, value: bool) -> None:
    for i, data in enumerate(loaded_data.value.data):
        loaded_data.value[i] = data.replace(is_seen=value)

        for j, medicine in enumerate(data.medicines):
            loaded_data.value[i].medicines[j] = medicine.replace(is_seen=value)

    field_data.value = field_data.value.replace(is_seen=value)
    field_medicines.value = [m.replace(is_seen=value) for m in field_medicines.value]


def test_radio_group(rc: _RenderContext) -> None:
    """Test if the radio group correctly updates adjudication decision."""
    radio_group = _get_radio_group(rc)

    options = field_data.value.get_adjudication_decision_options()
    for i, option in enumerate(options):
        radio_group.v_model = i
        assert field_data.value.adjudication_decision == option


def test_submit_button_disabled_required_unfilled(rc: _RenderContext) -> None:
    """Test if the submit button is disabled when required fields are not filled."""
    with patch(get_patch_target(storage.Data.are_required_filled), return_value=False):
        rc = _render()

        assert _get_submit_button(rc).disabled, (
            "Submit button should be disabled when required fields are not filled"
        )


def test_submit_button_enabled_required_filled(rc: _RenderContext) -> None:
    """Test if the submit button is enabled when required fields are filled."""
    with patch(get_patch_target(storage.Data.are_required_filled), return_value=True):
        rc = _render()

        assert not _get_submit_button(rc).disabled, (
            "Submit button should be enabled when required fields are filled"
        )


def test_submit_not_sent_button_disabled(rc: _RenderContext) -> None:
    """Test if the submit not sent button is disabled when either all data are sent or
    there are not sent data with unfilled required fields.
    """
    _update_is_seen(value=True)

    with patch(get_patch_target(storage.Data.are_required_filled), return_value=False):
        rc = _render()

        assert _get_submit_not_sent_button(rc).disabled, (
            "Submit not sent button should be disabled when there are data that are "
            "not sent and required fields are not filled"
        )

    _update_is_seen(value=False)

    with patch(get_patch_target(storage.Data.are_required_filled), return_value=True):
        rc = _render()

        assert _get_submit_not_sent_button(rc).disabled, (
            "Submit not sent button should be disabled when there are data "
            "that are not sent and not seen"
        )

        with patch(
            get_patch_target(storage.Data.is_sent_successfully), return_value=True
        ):
            rc = _render()

            assert _get_submit_not_sent_button(rc).disabled, (
                "Submit not sent button should be disabled when all data are sent"
            )


def test_submit_not_sent_button_enabled(rc: _RenderContext) -> None:
    """Test if the submit not sent button is enabled when there are sent data with
    unfilled required fields.
    """
    _update_is_seen(value=True)

    with patch(get_patch_target(storage.Data.are_required_filled), return_value=True):
        rc = _render()

        assert not _get_submit_not_sent_button(rc).disabled, (
            "Submit not sent button should be enabled "
            "when all non-sent data has all required fields filled and all seen"
        )
