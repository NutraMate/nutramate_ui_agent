"""Test the Medicines component of the work page."""

from collections.abc import Iterable
from unittest.mock import patch

import pytest
from reacton.core import _RenderContext

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.pages.work import (
    _get_medicines,
    _init,
    field_medicines,
    medicine_index,
    loaded_data,
)
from tests.helpers.work.medicines import (
    delete_medicine,
    get_add_menu_items,
    get_brand_name_text_field,
    get_count,
    get_delete_button,
    get_delete_menu_items,
    get_dispense_in_pack_size_checkbox_finder,
    get_generic_name_text_field,
    get_next_button,
    get_page_text,
    get_prev_button,
    get_progress_bar,
    get_quantity_text_field,
    get_refills_text_field,
    get_search_by_radio_group,
    get_special_case_checkbox,
    get_title,
    get_total_quantity_text_field,
    navigate_medicine,
    render,
)
from tests.unit.pages import get_patch_target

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


def test_title_no_medicines(rc: _RenderContext) -> None:
    """Test that the title contains the correct page number
    when there are no medicines.
    """
    title = get_title(rc)

    field_medicines.value = []

    text: str = title.children[0]
    num = int(text.split("#")[1])

    assert num == 0, "The number should be 0 with no medicines"


def test_title_with_medicines(rc: _RenderContext) -> None:
    """Test that the title contains the correct page number
    when there are medicines.
    """
    title = get_title(rc)

    for i in range(NUM_MEDICINES):
        text: str = title.children[0]
        num = int(text.split("#")[1])

        assert num == i + 1, f"The number should be {i + 1} with {i + 1}th medicines"

        navigate_medicine(i + 1)


def test_medicine_count(rc: _RenderContext) -> None:
    """Test if the medicine count is correct."""
    for i in range(5):
        field_medicines.value = [storage.Medicine() for _ in range(i)]

        assert int(get_count(rc).children[0]) == i, (
            f"The count should be {i} with {i} medicines"
        )


def test_delete_button_disabled(rc: _RenderContext) -> None:
    """Test that the delete button is disabled when there are no medicines."""
    field_medicines.value = []

    assert get_delete_button(rc).disabled, (
        "Delete button should be disabled when there are no medicines"
    )


def test_delete_button_enabled(rc: _RenderContext) -> None:
    """Test if the delete button is enabled when there are at least 1 medicine."""
    for i in range(1, 5):
        field_medicines.value = [storage.Medicine() for _ in range(i)]

        assert not get_delete_button(rc).disabled, (
            f"Delete button should be enabled when there are {i} medicines"
        )


def test_delete_menu_items_count(rc: _RenderContext) -> None:
    """Test if the number of items in the delete menu is correct."""
    for i in range(1, 5):
        field_medicines.value = [storage.Medicine() for _ in range(i)]

        assert len(get_delete_menu_items(rc)) == i, (
            f"The number of menu items should be {i} with {i} medicines"
        )


def test_delete_menu_first_item_click(rc: _RenderContext) -> None:
    """Test if clicking the first menu item deletes the medicine."""
    first_menu_item = get_delete_menu_items(rc)[0]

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
    menu_item = get_delete_menu_items(rc)[target_index]

    menu_item.click()

    medicines = list(_get_medicines())

    assert len(medicines) == NUM_MEDICINES - 1, (
        "The number of medicines should decrease by 1 "
        "after clicking the middle menu item"
    )

    assert str(target_index) not in [medicine.brand_name for medicine in medicines], (
        "The middle medicine should be deleted after clicking the middle menu item"
    )

    rc = render()
    assert menu_item not in get_delete_menu_items(rc), (
        "The menu item should be deleted after clicking it"
    )


def test_delete_menu_last_item_click(rc: _RenderContext) -> None:
    """Test if clicking the last menu item deletes the medicine."""
    last_menu_item = get_delete_menu_items(rc)[-1]

    last_menu_item.click()

    medicines = list(_get_medicines())

    assert len(medicines) == NUM_MEDICINES - 1, (
        "The number of medicines should decrease by 1 after clicking the last menu item"
    )

    assert str(NUM_MEDICINES - 1) not in [
        medicine.brand_name for medicine in medicines
    ], "The last medicine should be deleted after clicking the last menu item"

    rc = render()
    assert last_menu_item not in get_delete_menu_items(rc), (
        "The menu item should be deleted after clicking it"
    )


def test_add_menu_items_count(rc: _RenderContext) -> None:
    """Test if the number of items in the add menu is correct."""
    for i in range(NUM_MEDICINES):
        menu_items = get_add_menu_items(rc)

        assert len(menu_items) == i + 1, (
            f"The number of menu items should be {i + 1} with {i} deleted medicines"
        )

        delete_medicine(i)


def test_add_menu_first_item(rc: _RenderContext) -> None:
    """Test if clicking the first menu item has medicine name New."""
    assert get_add_menu_items(rc)[0].children[0] == "New", (
        "The first menu item should have the text 'New'"
    )


def test_adding_new_medicine(rc: _RenderContext) -> None:
    """Test if adding a new medicine works correctly."""
    for i in range(NUM_MEDICINES):
        get_add_menu_items(rc)[0].click()

        assert len(list(_get_medicines())) == NUM_MEDICINES + i + 1, (
            "The number of medicines should increase by 1 "
            "after clicking the first menu item"
        )


def test_undoing_deleted_medicines(rc: _RenderContext) -> None:
    """Test if adding deleted medicines back works correctly."""
    for i in range(NUM_MEDICINES):
        delete_medicine(i)

        second_menu_item = get_add_menu_items(rc)[1]
        second_menu_item.click()

        assert str(i) in [medicine.brand_name for medicine in _get_medicines()], (
            "The first deleted medicine should be added back "
            "after clicking the second menu item"
        )

        assert str(i) in [medicine.strength for medicine in _get_medicines()], (
            "The added back medicine should preserve its data "
            "that the deleted medicine had"
        )

        assert len(get_add_menu_items(rc)) == 1, (
            "The added back medicine should not be in the add menu anymore"
        )


def test_search_by_radio_group_disable_text_field(rc: _RenderContext) -> None:
    """Test if selecting a search by radio group
    disables the corresponding text field.
    """
    radio_group = get_search_by_radio_group(rc)

    radio_group.v_model = 0
    assert not get_brand_name_text_field(rc).disabled, (
        "The brand name text field should not be disabled when "
        "brand name is selected from the radio group"
    )
    assert get_generic_name_text_field(rc).disabled, (
        "The generic name text field should be disabled when "
        "brand name is selected from the radio group"
    )

    radio_group.v_model = 1
    assert not get_generic_name_text_field(rc).disabled, (
        "The generic name text field should not be disabled when "
        "generic name is selected from the radio group"
    )
    assert get_brand_name_text_field(rc).disabled, (
        "The brand name text field should be disabled when "
        "generic name is selected from the radio group"
    )


def test_search_by_radio_group_select_name(rc: _RenderContext) -> None:
    """Test if selecting a search by radio group
    selects the correct medicine name.
    """
    brand_name = "my brand name"
    generic_name = "my generic name"
    names = [(brand_name, generic_name), (brand_name, ""), ("", generic_name)]

    for brand, generic in names:
        field_medicines.value = [
            storage.Medicine(
                BrandName=brand,
                GenericName=generic,
            )
        ]
        radio_group = get_search_by_radio_group(rc)

        radio_group.v_model = 0
        assert field_medicines.value[0].name == brand, (
            "The name should be the brand name when "
            "brand name is selected from the radio group"
        )

        radio_group.v_model = 1
        assert field_medicines.value[0].name == generic, (
            "The name should be the generic name when "
            "generic name is selected from the radio group"
        )


def test_total_quantity_update(rc: _RenderContext) -> None:
    """Test if the total quantity updates in realtime as quantity or refills update."""
    quantity_text_field = get_quantity_text_field(rc)
    total_quantity_text_field = get_total_quantity_text_field(rc)

    prev_total_quantity = get_total_quantity_text_field(rc).v_model
    quantity_text_field.v_model = "30"

    assert total_quantity_text_field.v_model != prev_total_quantity, (
        "Total quantity should update as quantity updates"
    )

    refills_text_field = get_refills_text_field(rc)

    prev_total_quantity = total_quantity_text_field.v_model
    refills_text_field.v_model = "5"
    assert total_quantity_text_field.v_model != prev_total_quantity, (
        "Total quantity should update as refills updates"
    )


def test_special_case_ticked(rc: _RenderContext) -> None:
    """Test if ticking special case checkbox displays
    the dispense in pack size checkbox.
    """
    special_case_checkbox = get_special_case_checkbox(rc)
    special_case_checkbox.v_model = True

    finder = get_dispense_in_pack_size_checkbox_finder(rc)
    finder.assert_single()

    assert not finder.widget.v_model, (
        "The value of the dispense in pack size checkbox should be False "
        "when special case checkbox is ticked"
    )


def test_special_case_unticked(rc: _RenderContext) -> None:
    """Test if unticking special case checkbox does not display
    the dispense in pack size checkbox.
    """
    special_case_checkbox = get_special_case_checkbox(rc)

    special_case_checkbox.v_model = False
    get_dispense_in_pack_size_checkbox_finder(rc).assert_empty()

    special_case_checkbox.v_model = True
    get_dispense_in_pack_size_checkbox_finder(rc).widget.v_model = True
    special_case_checkbox.v_model = False
    special_case_checkbox.v_model = True

    assert not get_dispense_in_pack_size_checkbox_finder(rc).widget.v_model, (
        "The value of the dispense in pack size checkbox should become False "
        "when special case checkbox is unticked"
    )


def test_prev_button_no_medicines(rc: _RenderContext) -> None:
    """Test if the prev button is disabled when there are no medicines."""
    field_medicines.value = []

    button = get_prev_button(rc)

    assert button.disabled, "Prev button should be disabled when there are no medicines"


def test_prev_button_first_page(rc: _RenderContext) -> None:
    """Test if the prev button is disabled on the first page."""
    button = get_prev_button(rc)

    assert button.disabled, "Prev button should be disabled on the first page"


def test_prev_button_required_unfilled(rc: _RenderContext) -> None:
    """Test if the prev button is disabled when required fields are not filled."""
    with patch(
        get_patch_target(storage.Medicine.are_required_filled), return_value=False
    ):
        rc = render()

        for i in range(NUM_MEDICINES):
            navigate_medicine(i)

            assert get_prev_button(rc).disabled, (
                f"Prev button should be disabled on {i + 1}th medicine "
                "when required fields are not filled"
            )


def test_prev_button_required_filled(rc: _RenderContext) -> None:
    """Test if the prev button is enabled when required fields are filled."""
    with patch(
        get_patch_target(storage.Medicine.are_required_filled), return_value=True
    ):
        rc = render()

        for i in range(NUM_MEDICINES):
            navigate_medicine(i)

            if i == 0:
                assert get_prev_button(rc).disabled, (
                    f"Prev button should be disabled on {i + 1}th medicine "
                    "when required fields are filled"
                )
                continue

            assert not get_prev_button(rc).disabled, (
                f"Prev button should be enabled on {i + 1}th medicine "
                "when required fields are filled"
            )


def test_prev_button_click(rc: _RenderContext) -> None:
    """Test if clicking the prev button works correctly."""
    button = get_prev_button(rc)

    prev_medicine_index = medicine_index.value

    button.click()

    assert medicine_index.value == prev_medicine_index, (
        "Clicking prev button from the first medicine should be no operation"
    )

    for i in range(1, NUM_MEDICINES):
        navigate_medicine(i)
        button = get_prev_button(rc)

        prev_medicine_index = medicine_index.value

        button.click()

        assert medicine_index.value == prev_medicine_index - 1, (
            f"Clicking prev button from the {i}th medicine "
            "should navigate to the previous medicine"
        )


def test_next_button_no_medicines(rc: _RenderContext) -> None:
    """Test if the next button is disabled when there are no medicines."""
    field_medicines.value = []

    assert get_next_button(rc).disabled, (
        "Next button should be disabled when there are no medicines"
    )


def test_next_button_last_page(rc: _RenderContext) -> None:
    """Test if the next button is disabled on the last page."""
    navigate_medicine(NUM_MEDICINES - 1)

    assert get_next_button(rc).disabled, (
        "Next button should be disabled on the last page"
    )


def test_next_button_required_unfilled(rc: _RenderContext) -> None:
    """Test if the next button is disabled when required fields are not filled."""
    with patch(
        get_patch_target(storage.Medicine.are_required_filled), return_value=False
    ):
        rc = render()

        for i in range(NUM_MEDICINES):
            navigate_medicine(i)

            assert get_next_button(rc).disabled, (
                f"Next button should be disabled on {i + 1}th medicine "
                "when required fields are not filled"
            )


def test_next_button_required_filled(rc: _RenderContext) -> None:
    """Test if the next button is enabled when required fields are filled."""
    with patch(
        get_patch_target(storage.Medicine.are_required_filled), return_value=True
    ):
        rc = render()

        for i in range(NUM_MEDICINES):
            navigate_medicine(i)

            button = get_next_button(rc)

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
    navigate_medicine(NUM_MEDICINES - 1)
    button = get_next_button(rc)

    prev_medicine_index = medicine_index.value
    button.click()

    assert medicine_index.value == prev_medicine_index, (
        "Clicking next button from the last medicine should be no operation"
    )

    for i in range(NUM_MEDICINES - 1):
        navigate_medicine(i)
        button = get_next_button(rc)

        prev_medicine_index = medicine_index.value
        button.click()

        assert medicine_index.value == prev_medicine_index + 1, (
            f"Clicking next button from the {i}th medicine "
            "should navigate to the next medicine"
        )


def test_progress_bar_no_medicines(rc: _RenderContext) -> None:
    """Test the value of the progress bar when there are no medicines."""
    field_medicines.value = []

    assert get_progress_bar(rc).value == 0, (
        "Progress bar should be 0 when there are no medicines"
    )


def test_progress_bar_with_medicines(rc: _RenderContext) -> None:
    """Test the value of the progress bar when there are medicines."""
    for i in range(NUM_MEDICINES):
        navigate_medicine(i)
        value = (i + 1) / NUM_MEDICINES * 100

        assert get_progress_bar(rc).value == value, (
            f"Progress bar should be {value} for the {i + 1}th medicine"
        )


def test_page_text_no_medicines(rc: _RenderContext) -> None:
    """Test the page text when there are no medicines."""
    field_medicines.value = []
    value = "0/0"

    assert get_page_text(rc).children[0] == value, (
        f"Page text should be '{value}' when there are no medicines"
    )


def test_page_text_with_medicines(rc: _RenderContext) -> None:
    """Test the page text when there are medicines."""
    for i in range(NUM_MEDICINES):
        navigate_medicine(i)
        value = f"{i + 1}/{NUM_MEDICINES}"

        assert get_page_text(rc).children[0] == value, (
            f"Page text should be '{value}' for the {i + 1}th medicine"
        )
