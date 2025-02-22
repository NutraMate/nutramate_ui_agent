"""Kroll API."""

import json
import logging
import os
import re
import time
import traceback
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, get_args, override

import numpy as np

from components.inputs import File
from utils import RequiredMixin

from . import prescription
from .exceptions import KrollError
from .ui_action import UIAction
from .ui_analysis import UIAnalysis

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Doctor(prescription.Doctor, RequiredMixin):
    """Doctor for Kroll."""

    @override
    def required_fields(self) -> list[str]:
        return ["first_name", "last_name", "phone", "suffix"]


@dataclass(frozen=True)
class Patient(prescription.Patient, RequiredMixin):
    """Patient for Kroll."""

    @override
    def required_fields(self) -> list[str]:
        return ["first_name", "last_name", "phn"]


@dataclass(frozen=True)
class Medicine(prescription.Medicine, RequiredMixin):
    """Medicine for Kroll."""

    @override
    def required_fields(self) -> list[str]:
        return ["name", "strength", "form", "sig_instruction", "route"]

    dispense_in_pack_size: bool = False


_AdjudicationDecision = Literal["Ignore", "Fill Later", "Fill Now"]


@dataclass(frozen=True)
class Data(RequiredMixin):
    """Kroll data."""

    doctor: Doctor = field(default_factory=Doctor)
    patient: Patient = field(default_factory=Patient)
    medicines: list[Medicine] = field(default_factory=list)
    prescription_date: datetime = field(default_factory=datetime.now)
    adjudication_decision: _AdjudicationDecision = get_args(_AdjudicationDecision)[0]
    prescription_file: File = field(default_factory=File)
    storage_path: Path = field(default_factory=Path)

    @override
    def required_fields(self) -> list[str]:
        return (
            self.doctor.required_fields() + self.patient.required_fields() + []
            if len(self.medicines) == 0
            else self.medicines[0].required_fields()
        )

    @override
    def are_required_filled(self) -> bool:
        """Check if all required fields are filled.

        :return: True if all required fields are filled, False otherwise
        """
        return all(
            (
                self.doctor.are_required_filled(),
                self.patient.are_required_filled(),
                all(m.are_required_filled() for m in self.medicines),
            )
        )

    @override
    def get_missing_fields(self) -> list[str]:
        return (
            [f"patient_{f}" for f in self.patient.get_missing_fields()]
            + [f"doctor_{f}" for f in self.doctor.get_missing_fields()]
            + [
                f"medicine_{i + 1}_{f}"
                for i, m in enumerate(self.medicines)
                for f in m.get_missing_fields()
            ]
        )

    @staticmethod
    def get_adjudication_decision_options() -> tuple[str]:
        """Return the adjudication decision options.

        :return: The adjudication decision options
        """
        return get_args(_AdjudicationDecision)


class ProcessPrescription:
    @override
    def __init__(self, data: Data, prescription_path: Path) -> None:
        self.pr_data = data
        self.pr_path = prescription_path

        self.ui_action = UIAction()

        self.script_image_pos = None
        self.patient_age = False
        self.patient_nursing = False

        self.kr_x, self.kr_y = 0, 0
        self.kr_size = []

        self.drop_off_s_checks = {
            "1": ["Import Script Image", "Scan Script"],
            "2": ["Patient Profile", "Drop-off"],
            "3": ["Clear All"],
        }

        self.patient_profile_s_checks = {
            "1": ["Quick Code"],
            "2": ["Profile", "Rxs"],
            "4": ["View", "Credit Cards"],
        }

        self.drug_profile_s_checks = {
            "1": ["Strength", "Form", "Roue"],
            "2": ["Order Drug", "Receive Drug"],
            "3": ["Drug Formulary", "Cancel"],
        }

    def error_return(self, message: str) -> dict[str, str]:
        self.ui_action.alt_hotkey("tab")
        logger.error(message)
        return {"error": message}

    def success_return(self, message: str) -> dict[str, str]:
        self.ui_action.alt_hotkey("tab")
        logger.info(message)
        return {"success": message}

    def _update_kroll_coordinates(self) -> None | Literal[False]:
        search_for = ["Start Screen"]
        search_result = self._find_words_positions(search_for, screen_section="quad_1")

        start_screen_pos = None
        for word in search_result:
            if word["word"] == "Start Screen" and len(word["positions"]):
                start_screen_pos = word["positions"][0]["pos_details"]["position"]
                break

        if start_screen_pos is None:
            return False

        kr_x, kr_y = start_screen_pos
        kr_x = int(kr_x - (0.25 * kr_x))
        kr_y = int(kr_y - (0.20 * kr_y))

        search_for = ["Calendar", "PIP"]
        search_result = self._find_words_positions(
            search_for, screen_section="right_half"
        )

        end_screen_x, end_screen_y = None, None
        for word in search_result:
            if word["word"] == "Calendar" and len(word["positions"]):
                end_screen_x = word["positions"][0]["pos_details"]["position"][0]

            if word["word"] == "PIP" and len(word["positions"]):
                end_screen_y = word["positions"][0]["pos_details"]["position"][1]

        screenshot = self.ui_action.full_screenshot()
        win_width, win_height = screenshot.size

        if end_screen_x:
            win_width = int(end_screen_x - kr_x)
            win_width += int(win_width * 0.05)

        if end_screen_y:
            win_height = int(end_screen_y - kr_y)

        self.kr_size = [win_width, win_height]

        self.ui_action.kr_w = win_width
        self.ui_action.kr_h = win_height

        self.kr_x, self.kr_y = self.ui_action.kr_x, self.ui_action.kr_y = kr_x, kr_y

        logger.info(
            f"Kroll window coordinates: {((self.kr_x, self.kr_y), self.kr_size)}"
        )

    def execute(self) -> dict[str, str]:
        try:
            logger.info("***** Starting Automation *****")

            # S1.0: open kroll software - should be accessible as alt+tab
            self.ui_action.alt_hotkey("tab")

            # S2.0: open kroll window and check if it's correct window
            self.ui_action.alt_hotkey("x")
            self.ui_action.sleep(1)

            s_checks = {
                "1": ["Start Screen", "Counsel Rx"],
                "2": ["Calendar", "Rx Counts"],
            }
            start_screen = self._on_correct_screen(s_checks)
            if not start_screen:
                return self.error_return("not able to find correct window - TELUS")
            logger.info("Found Kroll window")

            # S2.1: Get Kroll Window Screen
            self._update_kroll_coordinates()

            # S3.0: search and select patient
            patient_found, patient_message = self._select_patient()
            if not patient_found:
                return self.error_return(patient_message)

            # S3.1: check if any pop up window
            self._handle_pop_ups(search_for=["OK"], screen_section="center_50%")

            # S3.2: collecting patient details
            search_for = ["Ward", "Age"]
            search_result = self._find_words_positions(
                search_for, screen_section="left_half", right_node=1
            )

            # check if patient is in nursing or not and patient's age
            for word in search_result:
                if word["word"] == "Ward" and len(word["positions"]):
                    self.patient_nursing = True

                if word["word"] == "Age" and len(word["positions"]):
                    first_value = word["positions"][0]
                    if "right_node" in first_value and len(
                        first_value["right_node"]["position"]
                    ):
                        age = re.sub(r"[^0-9]", "", first_value["right_node"]["text"])
                        self.patient_age = int(age)

            logger.info("Patient is in Nursing Home: %s", self.patient_nursing)

            logger.info("Patient Age: %d", self.patient_age)

            # S3.3: move to drop off and check if on correct screen & Upload Prescription First
            drop_off_screen = self._on_correct_screen(
                self.drop_off_s_checks, action="f11"
            )
            if not drop_off_screen:
                return self.error_return("unable to load drop-off screen")

            logger.info("Moved from patient profile to drop-off screen")

            # S4: search and select doctor
            doctor_found, doctor_message = self._select_doctor()
            if not doctor_found:
                return self.error_return(doctor_message)

            # S5: fill prescription details:
            for rxs_details in self.pr_data.medicines:
                if not len(rxs_details.name):
                    continue

                # selecting latest rx
                clear_field = False
                rxs_fill_status, rx_message = self._select_rx(
                    rxs_details, clear_field=clear_field
                )
                if not rxs_fill_status:
                    return self.error_return(f"{rx_message}")

                # getting pack size only if needed
                pack_size = 0
                if rxs_details.dispense_in_pack_size:
                    pack_size, pack_size_message = self._rx_pack_size()

                    if pack_size:
                        logger.info(
                            f"Found Pack Size: {pack_size} for {rxs_details.name}, "
                            f"{rxs_details.strength}"
                        )
                    else:
                        logger.info(
                            f"Unable to find Pack Size for {rxs_details.name}, {rxs_details.strength}"
                        )
                        return self.error_return(
                            f"Unable to find Pack Size for {rxs_details.name}, "
                            f"{rxs_details.strength}"
                        )

                print(pack_size)
                # copy rx to new if already existed in patient's profile
                rx_existed, rx_message = self._select_existed_rx(rxs_details)
                if len(rx_message):
                    return self.error_return(rx_message)

                if rx_existed:
                    clear_field = True
                    logger.info("Found RX %s in patient's profile", rxs_details.name)
                    self._select_doctor()

                # selecting latest rx
                rxs_fill_status, rx_message = self._select_rx(
                    rxs_details, clear_field=clear_field
                )
                if not rxs_fill_status:
                    return self.error_return(f"{rx_message}")

                # update the drug usage with latest details
                self._rx_usage_update(rxs_details, pack_size, clear_field)
                logger.info("Updated RX usage details")

                # upload prescription file
                upload_status, upload_message = self._upload_pres_file(
                    self.pr_path.absolute()
                )
                if not upload_status:
                    return self.error_return(upload_message)
                logger.info("Uploaded prescription copy")

                drop_off_s_mini_checks = {
                    "2": ["Patient Profile", "Drop-off"],
                    "3": ["Clear All"],
                }
                drop_off_screen = self._on_correct_screen(
                    drop_off_s_mini_checks, action="f11"
                )
                if not drop_off_screen:
                    return self.error_return("not on correct screen - drop-off screen")

                self.ui_action.ctrl_hotkey("d")
                self.ui_action.ctrl_hotkey("s")
                logger.info("Saved RX, %s, %s", rxs_details.name, rxs_details.strength)

            # S7: click on fill-now
            # self.ui_action.ctrl_hotkey("f")

            jd_call = self.pr_data.adjudication_decision
            if jd_call != "Ignore":
                self.ui_action.sleep(1)

                search_for = [jd_call]
                search_result = self._find_words_positions(
                    search_for, screen_section="quad_4"
                )

                jd_button_pos = []
                for word in search_result:
                    if word["word"] in jd_call and len(word["positions"]):
                        jd_button_pos = word["positions"][0]["pos_details"]["position"]

                if not len(jd_button_pos):
                    return self.error_return(f"Unable to find button {jd_call}")

                px, py = jd_button_pos
                self.ui_action.move_cursor_at(px, py)
                # self.ui_action.click_at(px, py)

            logger.info("***** Completed Automation *****")
            return self.success_return("process completed")
        except Exception as e:
            tb = traceback.format_exc()
            class_name = self.__class__.__name__
            func_name = traceback.extract_tb(e.__traceback__)[-1][2]

            error_message = {
                "error": str(e),
                "class": class_name,
                "function": func_name,
                "traceback": tb,  # Optional: Include full traceback in the response for debugging
            }

            return self.error_return(error_message)

    def _select_patient(self) -> tuple[bool, str]:
        # search patient using phn
        patient_phn = self.pr_data.patient.phn
        if len(patient_phn):
            self.ui_action.write_text(text=patient_phn)
            self.ui_action.action(action="f3")
            self.ui_action.sleep(0.5)

        patient_profile_screen = self._on_correct_screen(self.patient_profile_s_checks)
        if patient_profile_screen:
            logger.info("Found patient using PHN")
            return True, "found patient"

        # search patient using name and dob
        self.ui_action.alt_hotkey("x")

        patient_name = self.pr_data.patient.last_name
        patient_dob = _date2str(self.pr_data.patient.date_of_birth)

        if not len(patient_name) and not len(patient_dob):
            return False, "patient name and dob, not available"

        self.ui_action.write_text(text=patient_name)
        self.ui_action.action(action="f3")
        self.ui_action.sleep(0.5)

        s_checks = {
            "1": ["Last Name", "First Name", "Address"],
            "2": ["Calendar", "Copy Patient"],
        }
        patient_list_screen = self._on_correct_screen(s_checks, timeout=2)
        if not patient_list_screen:
            return False, "not on correct screen - patient's list"

        crop_type = "upper_half"
        col_checks = [
            "Last Name",
            "First Name",
            "Address",
            "City",
            "Birth",
            "Age",
            "Phone",
        ]
        l_name = self.pr_data.patient.last_name
        f_name = self.pr_data.patient.first_name
        phone = self.pr_data.patient.phone
        dob = _date2str(self.pr_data.patient.date_of_birth)
        address = self.pr_data.patient.address
        rc_keys = [l_name, f_name, address, dob, phone]
        record_data = self._record_from_table_data(
            col_checks, rc_keys, screen_section=crop_type, table_data=1
        )

        table_has_values = self._table_has_values(record_data["table_data"], col_checks)

        if not table_has_values:
            return False, f"no patient found with details {patient_name}, {patient_dob}"

        row_data = record_data["record_data"]["row_data"]
        row_pos = []
        for rc in row_data:
            if len(rc["position"]):
                row_pos = rc["position"]
                break

        if not len(row_pos):
            return False, "sorry, not able to get row position"

        px, py = row_pos
        self.ui_action.double_click_at(px, py)

        patient_profile_screen = self._on_correct_screen(self.patient_profile_s_checks)
        if patient_profile_screen:
            logger.info("Found patient using name & dob")
            return True, "found patient"

        return False, "sorry, something went wrong"

    def _select_doctor(self) -> tuple[bool, str]:
        doc_first_name = self.pr_data.doctor.first_name
        doc_last_name = self.pr_data.doctor.last_name

        doc_first_name = (
            doc_first_name[:2] if len(doc_first_name) > 2 else doc_first_name
        )
        doc_last_name = doc_last_name[:3] if len(doc_last_name) > 3 else doc_last_name

        doctor_name = f"{doc_last_name},{doc_first_name}"
        if not len(doctor_name):
            return False, "doctor's name detail not available"

        self.ui_action.ctrl_hotkey("o")
        self.ui_action.write_text(text=doctor_name, action="enter")

        self.ui_action.sleep(0.5)
        drop_off_screen = self._on_correct_screen(self.drop_off_s_checks, timeout=1)
        if drop_off_screen:
            return True, "found doctor directly"

        s_checks = {
            "1": ["Last Name", "First Name", "City"],
            "2": ["Insert New Doctor", "Change Columns"],
        }
        doctor_list_screen = self._on_correct_screen(s_checks, timeout=2)
        if not doctor_list_screen:
            return False, "not on correct screen - doctor's list"

        crop_type = "upper_half"
        col_checks = ["Last Name", "First Name", "City", "Prov", "Phone"]
        l_name = self.pr_data.doctor.last_name
        f_name = self.pr_data.doctor.first_name
        phone = self.pr_data.doctor.phone
        address = self.pr_data.doctor.address
        rc_keys = [l_name, f_name, address, phone]
        record_data = self._record_from_table_data(
            col_checks, rc_keys, screen_section=crop_type, table_data=1
        )

        table_has_values = self._table_has_values(record_data["table_data"], col_checks)

        if not table_has_values:
            return False, f"no doctor found with details {doctor_name}"

        row_data = record_data["record_data"]["row_data"]
        row_pos = []
        for rc in row_data:
            if len(rc["position"]):
                row_pos = rc["position"]
                break

        if not len(row_pos):
            return False, "sorry, not able to get row position"

        px, py = row_pos
        self.ui_action.double_click_at(px, py)

        drop_off_screen = self._on_correct_screen(self.drop_off_s_checks, action="f11")
        if drop_off_screen:
            return True, "found doctor from doctor's list using, {doctor_name}"

        return False, "sorry, something went wrong"

    def _select_rx(
        self, rxs_details: Medicine, *, clear_field: bool
    ) -> dict[bool, str]:
        self.ui_action.action("f11")

        rx_name = rxs_details.name
        rx_strength = re.sub(r"\D", "", rxs_details.strength)
        rx_search = f"{rx_name},{rx_strength}"

        self.ui_action.ctrl_hotkey("d")
        if clear_field:
            self.ui_action.ctrl_hotkey("a")
            self.ui_action.action("backspace")

        self.ui_action.write_text(text=rx_search, action="enter")

        self.ui_action.sleep(0.5)
        drop_off_screen = self._on_correct_screen(self.drop_off_s_checks, timeout=1)
        if drop_off_screen:
            logger.info(f"Found RX directly, {rx_search}")
            return True, f"found rx directly, {rx_search}"

        s_checks = {
            "1": ["Search Criteria", "BrandName", "Insert"],
            "2": ["Copy Drug", "Show Mixture Search"],
        }
        drug_list_screen = self._on_correct_screen(s_checks, timeout=2)
        if not drug_list_screen:
            return False, "not on correct screen - drug's list"

        crop_type = "upper_half"
        col_checks = [
            "BrandName",
            "GenericName",
            "Strength",
            "On Hand",
            "Pack Size",
            "DIN",
            "Form",
        ]

        rx_form = rxs_details.form
        rc_keys = [rx_name, rx_strength, rx_form]
        record_data = self._record_from_table_data(
            col_checks, rc_keys, screen_section=crop_type, table_data=1
        )
        print("record_data", record_data)

        table_has_values = self._table_has_values(record_data["table_data"], col_checks)

        if table_has_values:
            row_data = record_data["record_data"]["row_data"]
            row_pos = []
            for rc in row_data:
                if len(rc["position"]):
                    row_pos.append(rc["position"])

            if not len(row_pos):
                return False, "sorry, not able to get row position"

            mean_pos = np.mean(np.array(row_pos), axis=0).astype(int)
            px, py = mean_pos
            print(px, py)
            self.ui_action.double_click_at(px, py)

        else:
            al_drug_status, al_drug_message = self._select_alternative_drug(rx_search)
            if not al_drug_status:
                return False, al_drug_message

        drop_off_screen = self._on_correct_screen(self.drop_off_s_checks, action="f11")
        if drop_off_screen:
            return True, f"found drug from drug's list using, {rx_search}"

        return False, "sorry, something went wrong"

    def _select_alternative_drug(self, rx_search):
        self.ui_action.ctrl_hotkey("a")
        self.ui_action.action("enter")
        self.ui_action.action("enter")
        self.ui_action.alt_hotkey("g")

        drug_profile_screen = self._on_correct_screen(self.drug_profile_s_checks)
        if not drug_profile_screen:
            return False, f"not able to find any drug using, {rx_search}"

        crop_type = "lower_half"
        col_checks = [
            "DIN",
            "Drug",
            "Manufacturer",
            "Unit Cost",
            "On Hand",
            "Extra Info",
        ]
        table_data = self._extract_table_data(col_checks, screen_section=crop_type)

        table_has_values = self._table_has_values(table_data["table_data"], col_checks)
        if not table_has_values:
            return False, f"not able to find any drug using, {rx_search}"

        row_text = {}
        for col_info in table_data["table_data"]:
            if col_info["word"] in ["Unit Cost", "On Hand", "Extra Info"]:
                for row_key in col_info["rows"]:
                    if row_key not in row_text:
                        row_text[row_key] = [col_info["rows"][row_key]["text"]]
                    else:
                        row_text[row_key].append(col_info["rows"][row_key]["text"])

        for row_key, row_value in row_text.items():
            row_text[row_key] = " ".join(row_value)

        on_hand_data = {
            key: int(float(re.findall(r"\d+(?:\.\d+)?", text)[-1]))
            if re.findall(r"\d+(?:\.\d+)?", text)
            else 0
            for key, text in row_text.items()
        }

        values = np.array(list(on_hand_data.values()))
        keys = np.array(list(on_hand_data.keys()))
        max_value = np.max(values)

        if max_value > 0:
            max_index = keys[np.argmax(values)]
            logger.info(f"Alternative Drug: Row with max non-zero value: {max_index}")
            row_pos = []
            for col_info in table_data["table_data"]:
                if len(col_info["rows"][str(max_index)]["position"]):
                    row_pos = col_info["rows"][str(max_index)]["position"]
                    break

            px, py = row_pos
            self.ui_action.click_at(px, py)

        self.ui_action.action("enter")

        return True, ""

    def _select_existed_rx(self, rxs_details: Medicine) -> tuple[bool, str]:
        rx_existed = False
        rx_message = ""
        self.ui_action.action("f3")

        patient_profile_screen = self._on_correct_screen(self.patient_profile_s_checks)
        if not patient_profile_screen:
            rx_message = "unable to open patient profile"
            return rx_existed, rx_message
        self._handle_pop_ups(search_for=["OK"], screen_section="center_50%")

        self.ui_action.shift_hotkey("f3")
        self.ui_action.sleep(1)

        self.ui_action.alt_hotkey("o")
        self.ui_action.action("f")

        rx_search = f"{rxs_details.name}"
        self.ui_action.write_text(text=rx_search)

        self.ui_action.action("tab")
        self.ui_action.action("tab")
        self.ui_action.action("space")

        self.ui_action.sleep(0.5)
        self.ui_action.action("y")

        drop_off_screen = self._on_correct_screen(self.drop_off_s_checks)
        if drop_off_screen:
            rx_existed = True
            return rx_existed, rx_message

        drop_off_screen = self._on_correct_screen(self.drop_off_s_checks, action="f11")
        if drop_off_screen:
            return rx_existed, rx_message

        return rx_existed, "sorry, something went wrong"

    def _rx_pack_size(self) -> tuple[bool, str]:
        self.ui_action.action(action="f5")

        drug_profile_screen = self._on_correct_screen(self.drug_profile_s_checks)
        if not drug_profile_screen:
            return False, "not on correct screen - drug details"

        # S3.2: collecting patient details
        search_for = ["Pack Size"]
        search_result = self._find_words_positions(
            search_for, screen_section="quad_3", right_node=1
        )

        pack_size = 0
        for word in search_result:
            if word["word"] == "Pack Size" and len(word["positions"]):
                first_value = word["positions"][0]
                if "right_node" in first_value and len(
                    first_value["right_node"]["position"]
                ):
                    pack_size_text = first_value["right_node"]["text"]
                    match = re.search(r"[-+]?\d*\.?\d+", pack_size_text)

                    if match:
                        pack_size = match.group()
                        break

        if pack_size:
            drop_off_screen = self._on_correct_screen(
                self.drop_off_s_checks, action="f11"
            )
            if drop_off_screen:
                return True, "moved from patient drug details to drop-off"

        return False, "unable to find pack size"

    def _rx_usage_update(
        self, rxs_details: Medicine, pack_size: float, *, clear_field: bool = False
    ) -> None:
        qty = str(rxs_details.quantity)

        if rxs_details.dispense_in_pack_size and pack_size:
            new_disp_qty = float(rxs_details.quantity) / float(pack_size)
            if new_disp_qty % 1 == 0:
                new_disp_qty = max(1, int(new_disp_qty))
            else:
                new_disp_qty = int(float(new_disp_qty)) + 1

            logger.info("Old Disp QTY: %d", rxs_details.quantity)
            qty = format(new_disp_qty * float(pack_size), ".2f")

        self.ui_action.ctrl_hotkey("d")

        sig = (
            "1T"
            if not len(rxs_details.sig_instruction)
            else rxs_details.sig_instruction
        )
        if self.patient_age is not False and self.patient_age <= 14:
            sig = sig.replace("TAKE", "GIVE")
        logger.info("SIG: %s", sig)
        self.ui_action.action("tab")
        if clear_field:
            self.ui_action.ctrl_hotkey("a")
            self.ui_action.action("backspace")
        self.ui_action.write_text(text=sig)

        if self.patient_nursing:
            qty = "28"
            refills = "0"
            days = "28"
            auth_qty = "30"
        else:
            qty = "1" if not len(qty) else qty
            refills = rxs_details.refills
            days = rxs_details.days
            auth_qty = format(float(qty) + float(x=refills), ".2f")

        logger.info("DISP QTY: %s", qty)
        logger.info("Refills: %s", refills)
        logger.info("Days: %s", days)
        logger.info("AUTH QTY: %s", auth_qty)

        self.ui_action.action("tab")
        if clear_field:
            self.ui_action.ctrl_hotkey("a")
            self.ui_action.action("backspace")
        self.ui_action.write_text(text=qty)

        self.ui_action.action("tab")
        if clear_field:
            self.ui_action.ctrl_hotkey("a")
            self.ui_action.action("backspace")
        self.ui_action.write_text(text=refills)

        self.ui_action.action("tab")
        if clear_field:
            self.ui_action.ctrl_hotkey("a")
            self.ui_action.action("backspace")
        self.ui_action.write_text(text=days)

        if self.patient_nursing:
            search_for = ["Auth Qty"]
            search_result = self._find_words_positions(
                search_for, screen_section="quad_4"
            )

            for word in search_result:
                if word["word"] == "Auth Qty" and len(word["positions"]):
                    auth_qty_pos = word["positions"][0]["pos_details"]["position"]

                    if len(auth_qty_pos):
                        px, py = auth_qty_pos
                        px += int(px * 0.05)

                        self.ui_action.click_at(px, py)
                        self.ui_action.ctrl_hotkey("a")
                        self.ui_action.action("backspace")
                        self.ui_action.write_text(text=auth_qty)

    def _upload_pres_file(self, pres_path: os.PathLike) -> tuple[bool, str]:
        search_for = ["Scan Script Image", "Import Script Image"]
        search_result = self._find_words_positions(
            search_for, screen_section="left_half"
        )

        upload_button = []
        for word in search_result:
            if word["word"] in search_for and len(word["positions"]):
                upload_button = word["positions"][0]["pos_details"]["position"]

        if not len(upload_button):
            return False, "unable to find button to upload script image"

        logger.info(f"Found upload script button @ {upload_button}")

        script_x, script_y = upload_button
        self.ui_action.click_at(script_x, script_y)

        try:
            self._handle_pop_ups(
                search_for=["Cancel"], screen_section="lower_half", timeout=30, sleep=3
            )
            self._handle_pop_ups(
                search_for=["OK"], screen_section="full", timeout=30, sleep=3
            )

            self.ui_action.ctrl_hotkey("l")
            self.ui_action.action("o")

            self.ui_action.sleep(1)
            self.ui_action.write_text(text=str(pres_path), action="enter")
            self.ui_action.ctrl_hotkey("s")
        except Exception as e:
            return False, str(e)
        else:
            return True, ""

    def _handle_pop_ups(
        self,
        search_for: Iterable[str],
        screen_section: str,
        timeout: float = 10,
        sleep: float = 0.5,
    ) -> None:
        start_time = time.time()
        while True:
            self.ui_action.sleep(sleep)
            search_result = self._find_words_positions(
                search_for, screen_section=screen_section
            )
            logger.info("Search Result: %s", search_result)

            if not len(search_result):
                break

            no_pop_up = True
            for word in search_result:
                for key in search_for:
                    if word["word"] == key and len(word["positions"]):
                        no_pop_up = False
                        px, py = word["positions"][0]["pos_details"]["position"]
                        self.ui_action.move_cursor_at(px, py)
                        self.ui_action.action("right")
                        self.ui_action.action("enter")
                        self.ui_action.click_at(px, py)

            if no_pop_up:
                break

            time_threshold = time.time() - start_time
            if time_threshold > timeout:
                break

    def _find_words_positions(
        self, search_for, screen_section: str = "full", screen_data=0, right_node=0
    ):
        win_corr = [self.kr_x, self.kr_y]
        rt_params = {"screen_data": screen_data, "right_node": right_node}

        screenshot = self.ui_action.full_screenshot()
        ui_web_agent = UIAnalysis(
            screenshot,
            win_corr=win_corr,
            win_size=self.kr_size,
            screen_section=screen_section,
        )
        res = ui_web_agent.find_words_positions(search_for, rt_params)

        search_result = []
        for s_word in search_for:
            for word in res["words_positions"]:
                if word["word"] == s_word:
                    search_result.append(word)

        return search_result

    def _extract_table_data(
        self, col_checks, screen_section: str = "full"
    ) -> dict[str, Any]:
        win_corr = [self.kr_x, self.kr_y]
        rt_params = {}

        screenshot = self.ui_action.full_screenshot()
        ui_web_agent = UIAnalysis(
            screenshot,
            win_corr=win_corr,
            win_size=self.kr_size,
            screen_section=screen_section,
        )
        res = ui_web_agent.extract_table_data(col_checks, rt_params)

        return res

    def _record_from_table_data(
        self, col_checks, rc_keys, screen_section: str = "full", table_data=0
    ):
        win_corr = [self.kr_x, self.kr_y]
        rt_params = {"table_data": table_data}

        screenshot = self.ui_action.full_screenshot()
        ui_web_agent = UIAnalysis(
            screenshot,
            win_corr=win_corr,
            win_size=self.kr_size,
            screen_section=screen_section,
        )
        res = ui_web_agent.record_from_table_data(col_checks, rc_keys, rt_params)

        return res

    @staticmethod
    def _table_has_values(table_data, col_checks) -> bool:
        table_has_values = False
        for col_info in table_data:
            if col_info["word"] in col_checks:
                for row_key in col_info["rows"]:
                    if len(col_info["rows"][row_key]["position"]):
                        table_has_values = True
                        break

            if table_has_values:
                break

        return table_has_values

    def _on_correct_screen(
        self, s_checks, screen_section: str = "full", timeout: float = 5, action=None
    ) -> bool:
        win_corr = [self.kr_x, self.kr_y]
        rt_params = {}

        start_time = time.time()
        on_correct_screen = False

        while True:
            if action == "f11":
                self.ui_action.action(action="f11")
                self.ui_action.sleep(0.5)

            screenshot = self.ui_action.full_screenshot()
            ui_web_agent = UIAnalysis(
                screenshot,
                win_corr=win_corr,
                win_size=self.kr_size,
                screen_section=screen_section,
            )
            res = ui_web_agent.on_correct_screen(s_checks, rt_params)

            if res["on_correct_screen"]:
                on_correct_screen = True
                break

            time_threshold = time.time() - start_time
            if time_threshold > timeout:
                break

        return on_correct_screen


def _date2str(date: datetime) -> str:
    return date.strftime("%d-%b-%Y")


def send(data: Data) -> None:
    """Send data to Kroll.

    :param data: Data to send
    :raise: KrollError if sending data fails
    """
    # ruff: noqa: ERA001

    # return print(data)

    prescription_path = data.storage_path / "sample_pdf.pdf"

    try:
        data.storage_path.mkdir(parents=True, exist_ok=True)

        with prescription_path.open("wb") as f:
            f.write(data.prescription_file.data)

        data_dict = asdict(
            data,
            dict_factory=lambda fields: {
                k: _date2str(v) if isinstance(v, datetime) else v for k, v in fields
            },
        )
        data_dict.pop("prescription_file")
        data_dict.pop("storage_path")

        with (data.storage_path / "prescription.json").open("w") as f:
            json.dump(data_dict, f, indent=4)
    except Exception as e:
        raise KrollError("Failed to save data") from e

    try:
        result = ProcessPrescription(data, prescription_path).execute()
    except Exception as e:
        raise KrollError("Failed to send data to kroll") from e

    if "error" in result:
        raise KrollError(result["error"])


__all__ = [
    "Data",
    "Doctor",
    "Medicine",
    "Patient",
    "send",
]
