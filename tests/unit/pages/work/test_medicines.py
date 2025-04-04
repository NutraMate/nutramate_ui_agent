"""Test the Medicines component of the work page."""

from collections.abc import Iterable
from typing import cast
from unittest.mock import patch

import pytest
import solara
from ipyvuetify import (
    Btn,
    Checkbox,
    Html,
    ProgressLinear,
    Select,
    TextField,
)
from reacton.core import _RenderContext
from reacton.find import Finder

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.pages.work import (
    Medicines,
    _get_medicines,
    _init,
    field_data,
    field_medicines,
    medicine_index,
    work,
)
from tests.unit.pages import get_patch_target

WORK_NAME = "test"
NUM_DATA = 3
NUM_MEDICINES = 3


@pytest.fixture
def rc() -> Iterable[_RenderContext]:
    """Fixture that runs for each test case."""
    w = storage.create(WORK_NAME)
    work.value = w.replace(data=storage.create_mock_data(WORK_NAME, NUM_DATA))
    work.value.save()

    _init(WORK_NAME)
    field_medicines.value = [
        storage.Medicine(brand_name=str(i), sig_instruction=str(i))
        for i in range(NUM_MEDICINES)
    ]

    yield _render()

    storage.clear()


def _render() -> _RenderContext:
    return solara.render(Medicines())[1]


def _get_title(rc: _RenderContext) -> Html:
    return cast("Html", rc.find(meta_ref="medicine_title").widget)


def _get_count(rc: _RenderContext) -> Html:
    return cast("Html", rc.find(meta_ref="medicine_count").widget)


def _get_delete_button(rc: _RenderContext) -> Btn:
    return cast("Btn", rc.find(Btn, meta_ref="medicine_delete_button").widget)


def _get_delete_menu_items(rc: _RenderContext) -> list[Btn]:
    return cast("list[Btn]", rc.find(Btn, meta_ref="medicine_delete_menu_item").widgets)


def _get_add_button(rc: _RenderContext) -> Btn:
    return cast("Btn", rc.find(Btn, meta_ref="medicine_add_button").widget)


def _get_add_menu_items(rc: _RenderContext) -> list[Btn]:
    return cast("list[Btn]", rc.find(Btn, meta_ref="medicine_add_menu_item").widgets)


def _get_name_type_select_finder(rc: _RenderContext) -> Finder[Select]:
    return cast(
        "Finder[Select]",
        rc.find(Select, meta_ref="medicine_name_type_select"),
    )


def _get_name_text_field_finder(rc: _RenderContext) -> Finder[TextField]:
    return cast(
        "Finder[TextField]",
        rc.find(meta_ref="medicine_name_text_field").find(TextField),
    )


def _get_brand_name_text_field_finder(rc: _RenderContext) -> Finder[TextField]:
    return cast(
        "Finder[TextField]",
        rc.find(meta_ref="medicine_brand_name_text_field").find(TextField),
    )


def _get_quantity_text_field(rc: _RenderContext) -> TextField:
    return cast(
        "TextField",
        rc.find(meta_ref="medicine_quantity_text_field").find(TextField).widget,
    )


def _get_refills_text_field(rc: _RenderContext) -> TextField:
    return cast(
        "TextField",
        rc.find(meta_ref="medicine_refills_text_field").find(TextField).widget,
    )


def _get_total_quantity_text_field(rc: _RenderContext) -> TextField:
    return cast(
        "TextField",
        rc.find(meta_ref="medicine_total_quantity_text_field").find(TextField).widget,
    )


def _get_special_case_checkbox(rc: _RenderContext) -> Checkbox:
    return cast(
        "Checkbox",
        rc.find(Checkbox, meta_ref="medicine_special_case_checkbox").widget,
    )


def _get_dispense_in_pack_size_checkbox_finder(rc: _RenderContext) -> Finder[Checkbox]:
    return cast(
        "Finder[Checkbox]",
        rc.find(Checkbox, meta_ref="medicine_dispense_in_pack_size_checkbox"),
    )


def _get_prev_button(rc: _RenderContext) -> Btn:
    return cast("Btn", rc.find(Btn, meta_ref="medicine_prev_button").widget)


def _get_progress_bar(rc: _RenderContext) -> ProgressLinear:
    return cast("ProgressLinear", rc.find(ProgressLinear).widget)


def _get_page_text(rc: _RenderContext) -> Html:
    return cast("Html", rc.find(meta_ref="medicine_page_text").widget)


def _get_next_button(rc: _RenderContext) -> Btn:
    return cast("Btn", rc.find(Btn, meta_ref="medicine_next_button").widget)


def _delete_medicine(index: int) -> None:
    field_medicines.value = [
        *field_medicines.value[:index],
        field_medicines.value[index].replace(is_deleted=True),
        *field_medicines.value[index + 1 :],
    ]


def _navigate_medicine(index: int) -> None:
    medicine_index.value = index
    field_data.value = field_data.value.replace(medicine_index=index)


def test_title_no_medicines(rc: _RenderContext) -> None:
    """Test that the title contains the correct page number
    when there are no medicines.
    """
    title = _get_title(rc)

    field_medicines.value = []

    text: str = title.children[0]
    num = int(text.split("#")[1])

    assert num == 0, "The number should be 0 with no medicines"


def test_title_with_medicines(rc: _RenderContext) -> None:
    """Test that the title contains the correct page number
    when there are medicines.
    """
    title = _get_title(rc)

    for i in range(NUM_MEDICINES):
        text: str = title.children[0]
        num = int(text.split("#")[1])

        assert num == i + 1, f"The number should be {i + 1} with {i + 1}th medicines"

        _navigate_medicine(i + 1)


def test_medicine_count(rc: _RenderContext) -> None:
    """Test if the medicine count is correct."""
    for i in range(5):
        field_medicines.value = [storage.Medicine() for _ in range(i)]

        assert int(_get_count(rc).children[0]) == i, (
            f"The count should be {i} with {i} medicines"
        )


def test_delete_button_disabled(rc: _RenderContext) -> None:
    """Test that the delete button is disabled when there are no medicines."""
    field_medicines.value = []

    assert _get_delete_button(rc).disabled, (
        "Delete button should be disabled when there are no medicines"
    )


def test_delete_button_enabled(rc: _RenderContext) -> None:
    """Test if the delete button is enabled when there are at least 1 medicine."""
    for i in range(1, 5):
        field_medicines.value = [storage.Medicine() for _ in range(i)]

        assert not _get_delete_button(rc).disabled, (
            f"Delete button should be enabled when there are {i} medicines"
        )


def test_delete_menu_items_count(rc: _RenderContext) -> None:
    """Test if the number of items in the delete menu is correct."""
    for i in range(1, 5):
        field_medicines.value = [storage.Medicine() for _ in range(i)]

        assert len(_get_delete_menu_items(rc)) == i, (
            f"The number of menu items should be {i} with {i} medicines"
        )


def test_delete_menu_first_item_click(rc: _RenderContext) -> None:
    """Test if clicking the first menu item deletes the medicine."""
    first_menu_item = _get_delete_menu_items(rc)[0]

    first_menu_item.click()

    medicines = list(_get_medicines())

    assert len(medicines) == NUM_MEDICINES - 1, (
        "The number of medicines should decrease by 1 "
        "after clicking the first menu item"
    )

    assert str(0) not in [medicine.brand_name for medicine in medicines], (
        "The first medicine should be deleted after clicking the first menu item"
    )


def test_delete_menu_middle_item_click(rc: _RenderContext) -> None:
    """Test if clicking a menu item deletes the medicine."""
    target_index = NUM_MEDICINES // 2
    menu_item = _get_delete_menu_items(rc)[target_index]

    menu_item.click()

    medicines = list(_get_medicines())

    assert len(medicines) == NUM_MEDICINES - 1, (
        "The number of medicines should decrease by 1 "
        "after clicking the middle menu item"
    )

    assert str(target_index) not in [medicine.brand_name for medicine in medicines], (
        "The middle medicine should be deleted after clicking the middle menu item"
    )

    rc = _render()
    assert menu_item not in _get_delete_menu_items(rc), (
        "The menu item should be deleted after clicking it"
    )


def test_delete_menu_last_item_click(rc: _RenderContext) -> None:
    """Test if clicking the last menu item deletes the medicine."""
    last_menu_item = _get_delete_menu_items(rc)[-1]

    last_menu_item.click()

    medicines = list(_get_medicines())

    assert len(medicines) == NUM_MEDICINES - 1, (
        "The number of medicines should decrease by 1 after clicking the last menu item"
    )

    assert str(NUM_MEDICINES - 1) not in [
        medicine.brand_name for medicine in medicines
    ], "The last medicine should be deleted after clicking the last menu item"

    rc = _render()
    assert last_menu_item not in _get_delete_menu_items(rc), (
        "The menu item should be deleted after clicking it"
    )


def test_add_menu_items_count(rc: _RenderContext) -> None:
    """Test if the number of items in the add menu is correct."""
    for i in range(NUM_MEDICINES):
        menu_items = _get_add_menu_items(rc)

        assert len(menu_items) == i + 1, (
            f"The number of menu items should be {i + 1} with {i} deleted medicines"
        )

        _delete_medicine(i)


def test_adding_new_medicine(rc: _RenderContext) -> None:
    """Test if adding a new medicine works correctly."""
    for i in range(NUM_MEDICINES):
        _get_add_menu_items(rc)[0].click()

        assert len(list(_get_medicines())) == NUM_MEDICINES + i + 1, (
            "The number of medicines should increase by 1 "
            "after clicking the first menu item"
        )


def test_undoing_deleted_medicines(rc: _RenderContext) -> None:
    """Test if adding deleted medicines back works correctly."""
    for i in range(NUM_MEDICINES):
        _delete_medicine(i)

        second_menu_item = _get_add_menu_items(rc)[1]
        second_menu_item.click()

        assert str(i) in [medicine.brand_name for medicine in _get_medicines()], (
            "The first deleted medicine should be added back "
            "after clicking the second menu item"
        )

        assert str(i) in [medicine.sig_instruction for medicine in _get_medicines()], (
            "The added back medicine should preserve its data "
            "that the deleted medicine had"
        )

        assert len(_get_add_menu_items(rc)) == 1, (
            "The added back medicine should not be in the add menu anymore"
        )


def test_brand_name_text_field_visible_without_generic_name(rc: _RenderContext) -> None:
    """Test if the text field for brand name is visible
    when a medicine has no generic name.
    """
    field_medicines.value = [storage.Medicine()]
    _navigate_medicine(0)

    _get_brand_name_text_field_finder(rc).assert_single()


def test_brand_name_text_field_hidden_with_generic_name(rc: _RenderContext) -> None:
    """Test if the text field for brand name is hidden
    when a medicine has generic name.
    """
    field_medicines.value = [storage.Medicine(generic_name="generic name")]
    _navigate_medicine(0)

    _get_brand_name_text_field_finder(rc).assert_empty()


def test_name_select_type_visible_with_generic_name(rc: _RenderContext) -> None:
    """Test if the select component for name type is visible
    when a medicine has generic name.
    """
    field_medicines.value = [storage.Medicine(generic_name="generic name")]
    _navigate_medicine(0)

    _get_name_type_select_finder(rc).assert_single()


def test_name_select_type_hidden_without_generic_name(rc: _RenderContext) -> None:
    """Test if the select component for name type is hidden
    when a medicine has no generic name.
    """
    field_medicines.value = [storage.Medicine()]
    _navigate_medicine(0)

    _get_name_type_select_finder(rc).assert_empty()


def test_name_text_field_visible_with_generic_name(rc: _RenderContext) -> None:
    """Test if the text field for name is visible
    when a medicine has generic name.
    """
    field_medicines.value = [storage.Medicine(generic_name="generic name")]
    _navigate_medicine(0)

    _get_name_text_field_finder(rc).assert_single()


def test_name_field_hidden_without_generic_name(rc: _RenderContext) -> None:
    """Test if the text field for name is hidden
    when a medicine has no generic name.
    """
    field_medicines.value = [storage.Medicine()]
    _navigate_medicine(0)

    _get_name_text_field_finder(rc).assert_empty()


def test_name_type_select_update_text_field(rc: _RenderContext) -> None:
    """Test if the selecting a name type updates the text field."""
    brand_name = "my brand name"
    generic_name = "my generic name"
    field_medicines.value = [
        storage.Medicine(brand_name=brand_name, generic_name=generic_name)
    ]
    _navigate_medicine(0)

    select = _get_name_type_select_finder(rc).widget
    text_field = _get_name_text_field_finder(rc).widget

    select.v_model = 0
    assert text_field.v_model == brand_name

    select.v_model = 1
    assert text_field.v_model == generic_name


def test_total_quantity_update(rc: _RenderContext) -> None:
    """Test if the total quantity updates in realtime as quantity or refills update."""
    quantity_text_field = _get_quantity_text_field(rc)
    total_quantity_text_field = _get_total_quantity_text_field(rc)

    prev_total_quantity = _get_total_quantity_text_field(rc).v_model
    quantity_text_field.v_model = "30"

    assert total_quantity_text_field.v_model != prev_total_quantity, (
        "Total quantity should update as quantity updates"
    )

    refills_text_field = _get_refills_text_field(rc)

    prev_total_quantity = total_quantity_text_field.v_model
    refills_text_field.v_model = "5"
    assert total_quantity_text_field.v_model != prev_total_quantity, (
        "Total quantity should update as refills updates"
    )


def test_special_case_ticked(rc: _RenderContext) -> None:
    """Test if ticking special case checkbox displays
    the dispense in pack size checkbox.
    """
    special_case_checkbox = _get_special_case_checkbox(rc)
    special_case_checkbox.v_model = True

    finder = _get_dispense_in_pack_size_checkbox_finder(rc)
    finder.assert_single()

    assert not finder.widget.v_model, (
        "The value of the dispense in pack size checkbox should be False "
        "when special case checkbox is ticked"
    )


def test_special_case_unticked(rc: _RenderContext) -> None:
    """Test if unticking special case checkbox does not display
    the dispense in pack size checkbox.
    """
    special_case_checkbox = _get_special_case_checkbox(rc)

    special_case_checkbox.v_model = False
    _get_dispense_in_pack_size_checkbox_finder(rc).assert_empty()

    special_case_checkbox.v_model = True
    _get_dispense_in_pack_size_checkbox_finder(rc).widget.v_model = True
    special_case_checkbox.v_model = False
    special_case_checkbox.v_model = True

    assert not _get_dispense_in_pack_size_checkbox_finder(rc).widget.v_model, (
        "The value of the dispense in pack size checkbox should become False "
        "when special case checkbox is unticked"
    )


def test_prev_button_no_medicines(rc: _RenderContext) -> None:
    """Test if the prev button is disabled when there are no medicines."""
    field_medicines.value = []

    button = _get_prev_button(rc)

    assert button.disabled, "Prev button should be disabled when there are no medicines"


def test_prev_button_first_page(rc: _RenderContext) -> None:
    """Test if the prev button is disabled on the first page."""
    button = _get_prev_button(rc)

    assert button.disabled, "Prev button should be disabled on the first page"


def test_prev_button_required_unfilled(rc: _RenderContext) -> None:
    """Test if the prev button is disabled when required fields are not filled."""
    with patch(
        get_patch_target(storage.Medicine.are_required_filled), return_value=False
    ):
        rc = _render()

        for i in range(NUM_MEDICINES):
            _navigate_medicine(i)

            assert _get_prev_button(rc).disabled, (
                f"Prev button should be disabled on {i + 1}th medicine "
                "when required fields are not filled"
            )


def test_prev_button_required_filled(rc: _RenderContext) -> None:
    """Test if the prev button is enabled when required fields are filled."""
    with patch(
        get_patch_target(storage.Medicine.are_required_filled), return_value=True
    ):
        rc = _render()

        for i in range(NUM_MEDICINES):
            _navigate_medicine(i)

            if i == 0:
                assert _get_prev_button(rc).disabled, (
                    f"Prev button should be disabled on {i + 1}th medicine "
                    "when required fields are filled"
                )
                continue

            assert not _get_prev_button(rc).disabled, (
                f"Prev button should be enabled on {i + 1}th medicine "
                "when required fields are filled"
            )


def test_prev_button_click(rc: _RenderContext) -> None:
    """Test if clicking the prev button works correctly."""
    button = _get_prev_button(rc)

    prev_medicine_index = medicine_index.value

    button.click()

    assert medicine_index.value == prev_medicine_index, (
        "Clicking prev button from the first medicine should be no operation"
    )

    for i in range(1, NUM_MEDICINES):
        _navigate_medicine(i)
        button = _get_prev_button(rc)

        prev_medicine_index = medicine_index.value

        button.click()

        assert medicine_index.value == prev_medicine_index - 1, (
            f"Clicking prev button from the {i}th medicine "
            "should navigate to the previous medicine"
        )


def test_next_button_no_medicines(rc: _RenderContext) -> None:
    """Test if the next button is disabled when there are no medicines."""
    field_medicines.value = []

    assert _get_next_button(rc).disabled, (
        "Next button should be disabled when there are no medicines"
    )


def test_next_button_last_page(rc: _RenderContext) -> None:
    """Test if the next button is disabled on the last page."""
    _navigate_medicine(NUM_MEDICINES - 1)

    assert _get_next_button(rc).disabled, (
        "Next button should be disabled on the last page"
    )


def test_next_button_required_unfilled(rc: _RenderContext) -> None:
    """Test if the next button is disabled when required fields are not filled."""
    with patch(
        get_patch_target(storage.Medicine.are_required_filled), return_value=False
    ):
        rc = _render()

        for i in range(NUM_MEDICINES):
            _navigate_medicine(i)

            assert _get_next_button(rc).disabled, (
                f"Next button should be disabled on {i + 1}th medicine "
                "when required fields are not filled"
            )


def test_next_button_required_filled(rc: _RenderContext) -> None:
    """Test if the next button is enabled when required fields are filled."""
    with patch(
        get_patch_target(storage.Medicine.are_required_filled), return_value=True
    ):
        rc = _render()

        for i in range(NUM_MEDICINES):
            _navigate_medicine(i)

            button = _get_next_button(rc)

            if i == NUM_MEDICINES - 1:
                assert button.disabled, (
                    f"Next button should be disabled on {i + 1}th medicine "
                    "when required fields are filled"
                )
                continue

            assert not button.disabled, (
                f"Next button should be enabled on {i + 1}th medicine "
                "when required fields are filled"
            )


def test_next_button_click(rc: _RenderContext) -> None:
    """Test if clicking the next button works correctly."""
    _navigate_medicine(NUM_MEDICINES - 1)
    button = _get_next_button(rc)

    prev_medicine_index = medicine_index.value
    button.click()

    assert medicine_index.value == prev_medicine_index, (
        "Clicking next button from the last medicine should be no operation"
    )

    for i in range(NUM_MEDICINES - 1):
        _navigate_medicine(i)
        button = _get_next_button(rc)

        prev_medicine_index = medicine_index.value
        button.click()

        assert medicine_index.value == prev_medicine_index + 1, (
            f"Clicking next button from the {i}th medicine "
            "should navigate to the next medicine"
        )


def test_progress_bar_no_medicines(rc: _RenderContext) -> None:
    """Test the value of the progress bar when there are no medicines."""
    field_medicines.value = []

    assert _get_progress_bar(rc).value == 0, (
        "Progress bar should be 0 when there are no medicines"
    )


def test_progress_bar_with_medicines(rc: _RenderContext) -> None:
    """Test the value of the progress bar when there are medicines."""
    for i in range(NUM_MEDICINES):
        _navigate_medicine(i)
        value = (i + 1) / NUM_MEDICINES * 100

        assert _get_progress_bar(rc).value == value, (
            f"Progress bar should be {value} for the {i + 1}th medicine"
        )


def test_page_text_no_medicines(rc: _RenderContext) -> None:
    """Test the page text when there are no medicines."""
    field_medicines.value = []
    value = "0/0"

    assert _get_page_text(rc).children[0] == value, (
        f"Page text should be '{value}' when there are no medicines"
    )


def test_page_text_with_medicines(rc: _RenderContext) -> None:
    """Test the page text when there are medicines."""
    for i in range(NUM_MEDICINES):
        _navigate_medicine(i)
        value = f"{i + 1}/{NUM_MEDICINES}"

        assert _get_page_text(rc).children[0] == value, (
            f"Page text should be '{value}' for the {i + 1}th medicine"
        )
