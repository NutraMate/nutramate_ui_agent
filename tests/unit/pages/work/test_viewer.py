"""Test the Viewer component of the work page."""

from collections.abc import Iterable
from typing import cast

import pytest
import solara
from ipyvuetify import Btn, Checkbox
from reacton.core import _RenderContext
from reacton.find import Finder

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.pages.work import Viewer, _init, work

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
    return solara.render(Viewer(work_name=WORK_NAME))[1]


def _get_scan_button(rc: _RenderContext) -> Btn:
    return cast("Btn", rc.find(Btn, meta_ref="viewer_scan_button").widget)


def _get_more_files_button(rc: _RenderContext) -> Btn:
    return cast("Btn", rc.find(Btn, meta_ref="viewer_more_files_button").widget)


def _get_more_scan_button(rc: _RenderContext) -> Btn:
    return cast("Btn", rc.find(Btn, meta_ref="viewer_more_scan_button").widget)


def _get_continue_with_error_checkbox(rc: _RenderContext) -> Checkbox:
    return cast(
        "Checkbox",
        rc.find(Checkbox, meta_ref="viewer_continue_with_error_checkbox").widget,
    )


def _get_re_extract_button(rc: _RenderContext) -> Btn:
    return cast("Btn", rc.find(Btn, meta_ref="viewer_re_extract_button").widget)


def _get_re_extract_all_button_finder(rc: _RenderContext) -> Finder[Btn]:
    return cast(
        "Finder[Btn]", rc.find(Btn, meta_ref="viewer_re_extract_all_button").widget
    )


def _get_delete_button(rc: _RenderContext) -> Btn:
    return cast("Btn", rc.find(Btn, meta_ref="viewer_delete_button").widget)


def _get_delete_all_button_finder(rc: _RenderContext) -> Finder[Btn]:
    return cast("Finder[Btn]", rc.find(Btn, meta_ref="viewer_delete_all_button"))
