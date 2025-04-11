"""Helper modules for Medicines section."""

from typing import cast

import solara
from ipyvuetify import (
    Btn,
    Checkbox,
    Html,
    ProgressLinear,
    RadioGroup,
    Select,
    TextField,
)
from reacton.core import _RenderContext
from reacton.find import Finder

from nutramate_ui_agent.pages.work import (
    Medicines,
    field_data,
    field_medicines,
    medicine_index,
)


def render() -> _RenderContext:
    """Render Medicines component.

    :return Render context of the Medicines component.
    """
    return solara.render(Medicines())[1]


def get_title(rc: _RenderContext) -> Html:
    """Get the title component."""
    return cast("Html", rc.find(meta_ref="medicine_title").widget)


def get_count(rc: _RenderContext) -> Html:
    """Get the count component."""
    return cast("Html", rc.find(meta_ref="medicine_count").widget)


def get_delete_button(rc: _RenderContext) -> Btn:
    """Get the delete button."""
    return rc.find(Btn, meta_ref="medicine_delete_button").widget


def get_delete_menu_items(rc: _RenderContext) -> list[Btn]:
    """Get the menu items for the delete button."""
    return cast("list[Btn]", rc.find(Btn, meta_ref="medicine_delete_menu_item").widgets)


def get_add_button(rc: _RenderContext) -> Btn:
    """Get the add button."""
    return rc.find(Btn, meta_ref="medicine_add_button").widget  # pragma: no cover


def get_add_menu_items(rc: _RenderContext) -> list[Btn]:
    """Get the menu items for the add button."""
    return cast("list[Btn]", rc.find(Btn, meta_ref="medicine_add_menu_item").widgets)


def get_name_type_select(rc: _RenderContext) -> Select:
    """Get the select component for name type."""
    return rc.find(Select, meta_ref="medicine_name_type_select").widget


def get_brand_name_text_field(rc: _RenderContext) -> TextField:
    """Get the text field for brand name."""
    return rc.find(meta_ref="medicine_brand_name_text_field").find(TextField).widget


def get_generic_name_text_field(rc: _RenderContext) -> TextField:
    """Get the text field for generic name."""
    return rc.find(meta_ref="medicine_generic_name_text_field").find(TextField).widget


def get_search_by_radio_group(rc: _RenderContext) -> RadioGroup:
    """Get the radio group for search by."""
    return rc.find(RadioGroup, meta_ref="medicine_search_by_radio_group").widget


def get_quantity_text_field(rc: _RenderContext) -> TextField:
    """Get the text field for quantity."""
    return rc.find(meta_ref="medicine_quantity_text_field").find(TextField).widget


def get_refills_text_field(rc: _RenderContext) -> TextField:
    """Get the text field for refill."""
    return rc.find(meta_ref="medicine_refills_text_field").find(TextField).widget


def get_total_quantity_text_field(rc: _RenderContext) -> TextField:
    """Get the text field for total quantity."""
    return rc.find(meta_ref="medicine_total_quantity_text_field").find(TextField).widget


def get_special_case_checkbox(rc: _RenderContext) -> Checkbox:
    """Get the checkbox for Special Case."""
    return rc.find(Checkbox, meta_ref="medicine_special_case_checkbox").widget


def get_dispense_in_pack_size_checkbox_finder(rc: _RenderContext) -> Finder[Checkbox]:
    """Get the finder of the checkbox for Dispense In Pack Size."""
    return cast(
        "Finder[Checkbox]",
        rc.find(Checkbox, meta_ref="medicine_dispense_in_pack_size_checkbox"),
    )


def get_prev_button(rc: _RenderContext) -> Btn:
    """Get the previous button."""
    return rc.find(Btn, meta_ref="medicine_prev_button").widget


def get_progress_bar(rc: _RenderContext) -> ProgressLinear:
    """Get the progress bar."""
    return rc.find(ProgressLinear).widget


def get_page_text(rc: _RenderContext) -> Html:
    """Get the page text."""
    return cast("Html", rc.find(Html, meta_ref="medicine_page_text").widget)


def get_next_button(rc: _RenderContext) -> Btn:
    """Get the next button."""
    return rc.find(Btn, meta_ref="medicine_next_button").widget


def delete_medicine(index: int) -> None:
    """Delete a medicine.
    :param index: The index of the medicine to delete.
    """
    field_medicines.value = [
        *field_medicines.value[:index],
        field_medicines.value[index].replace(is_deleted=True),
        *field_medicines.value[index + 1 :],
    ]


def navigate_medicine(index: int) -> None:
    """Navigate to a medicine.
    :param index: The index of the medicine to navigate.
    """
    medicine_index.value = index
    field_data.value = field_data.value.replace(medicine_index=index)
