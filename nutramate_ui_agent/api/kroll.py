"""Kroll API."""

import copy
import json
import logging
import os
import re
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, Self, TypedDict, get_args, override

import dateutil.parser
import numpy as np
import yaml

from components.inputs import File
from nutramate_ui_agent.api import storage
from utils import IS_PRODUCTION, JsonLike, RequiredMixin

from . import prescription
from .exceptions import KrollError
from .logger import Logger
from .ui_action import UIAction
from .ui_analysis import UIAnalysis

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_FLOW_CONFIG = os.path.join(
    BASE_DIR, "configs", "patient_prescription_uploader_flow.yml"
)


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Doctor(prescription.Doctor, RequiredMixin, JsonLike):
    """Doctor for Kroll."""

    Json = TypedDict(
        "Json",
        {
            "Title": str,
            "First-Name": str,
            "Last-Name": str,
            "Suffix": str,
            "Phone": str,
            "Fax": str,
            "Address": str,
        },
    )

    @override
    def required_fields(self) -> list[str]:
        return ["first_name", "last_name", "phone"]

    @override
    @staticmethod
    def from_json(json: Json, **kwargs: dict[str, Any]) -> Self:
        return Doctor(
            title=json["Title"],
            first_name=json["First-Name"],
            last_name=json["Last-Name"],
            suffix=json["Suffix"],
            phone=json["Phone"],
            fax=json["Fax"],
            address=json["Address"],
            **kwargs,
        )

    @override
    def to_json(self) -> Json:
        return {
            "Title": self.title,
            "First-Name": self.first_name,
            "Last-Name": self.last_name,
            "Suffix": self.suffix,
            "Phone": self.phone,
            "Fax": self.fax,
            "Address": self.address,
        }


@dataclass(frozen=True)
class Patient(prescription.Patient, RequiredMixin, JsonLike):
    """Patient for Kroll."""

    Json = TypedDict(
        "Json",
        {
            "First-Name": str,
            "Last-Name": str,
            "Phone": str,
            "Gender": str,
            "DOB": str,
            "PHN": str,
            "Address": str,
        },
    )

    _DATETIME_FORMAT = "%d/%m/%Y"

    @override
    def required_fields(self) -> list[str]:
        return ["first_name", "last_name", "phn"]

    @override
    @staticmethod
    def from_json(json: Json, **kwargs: dict[str, Any]) -> Self:
        return Patient(
            first_name=json["First-Name"],
            last_name=json["Last-Name"],
            phone=json["Phone"],
            gender=json["Gender"],
            date_of_birth=dateutil.parser.parse(json["DOB"]),
            phn=json["PHN"],
            address=json["Address"],
            **kwargs,
        )

    @override
    def to_json(self) -> Json:
        return {
            "First-Name": self.first_name,
            "Last-Name": self.last_name,
            "Phone": self.phone,
            "Gender": self.gender,
            "DOB": self.date_of_birth.strftime(self._DATETIME_FORMAT),
            "PHN": self.phn,
            "Address": self.address,
        }


@dataclass(frozen=True)
class Medicine(prescription.Medicine, RequiredMixin, JsonLike):
    """Medicine for Kroll."""

    is_seen: bool = False
    dispense_in_pack_size: bool = False

    Json = TypedDict(
        "Json",
        {
            "Name": str,
            "Strength": str,
            "Form": str,
            "Sig-Instruction": str,
            "Quantity": str,
            "Refills": str,
            "Days": str,
            "Route": str,
            "Special_Case": bool,
            "Additional_Action": str,
            "Disp_In_Pack_Size": bool,
        },
    )

    @override
    def required_fields(self) -> list[str]:
        return ["name", "sig_instruction", "route"]

    @override
    @staticmethod
    def from_json(json: Json, **kwargs: dict[str, Any]) -> Self:
        return Medicine(
            name=json["Name"],
            strength=json["Strength"],
            form=json["Form"],
            sig_instruction=json["Sig-Instruction"],
            quantity=int(
                json["Quantity"] if json["Quantity"] != "" else Medicine.quantity
            ),
            refills=int(json["Refills"] if json["Refills"] != "" else Medicine.refills),
            days=int(json["Days"] if json["Days"] != "" else Medicine.days),
            route=json["Route"],
            is_special_case=bool(json["Special_Case"]),
            additional_action=json["Additional_Action"],
            dispense_in_pack_size=bool(json["Disp_In_Pack_Size"]),
            **kwargs,
        )

    @override
    def to_json(self) -> Json:
        return {
            "Name": self.name,
            "Strength": self.strength,
            "Form": self.form,
            "Sig-Instruction": self.sig_instruction,
            "Quantity": str(self.quantity),
            "Refills": str(self.refills),
            "Days": str(self.days),
            "Route": self.route,
            "Special_Case": self.is_special_case,
            "Additional_Action": self.additional_action,
            "Disp_In_Pack_Size": self.dispense_in_pack_size,
        }


_AdjudicationDecision = Literal[
    "Ignore", "Fill Later", "Fill Now", "Finalize Work Order"
]


@dataclass(frozen=True)
class Data(RequiredMixin, JsonLike):
    """Kroll data."""

    work_name: str = ""
    prescription_name: str = ""

    doctor: Doctor = field(default_factory=Doctor)
    patient: Patient = field(default_factory=Patient)
    medicines: list[Medicine] = field(default_factory=list)
    prescription_date: datetime = field(default_factory=datetime.now)
    adjudication_decision: _AdjudicationDecision = get_args(_AdjudicationDecision)[0]
    prescription_file: File = field(default_factory=File)

    is_seen: bool = False
    is_sent: bool = False
    start_over: bool = True
    medicine_index: int = 0

    Json = TypedDict(
        "Json",
        {
            "Doctor-Details": Doctor.Json,
            "Patient-Details": Patient.Json,
            "Medicine-Details": list[Medicine.Json],
            "Prescription-Date": str,
            "Adjudication-Decision": _AdjudicationDecision,
            "Image-Path": str,
        },
    )

    @property
    def title(self) -> str:
        """Get the title of the prescription."""
        return self.patient.full_name or self.prescription_file.name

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

    @override
    @staticmethod
    def from_json(json: Json, **kwargs: dict[str, Any]) -> Self:
        return Data(
            doctor=Doctor.from_json(json["Doctor-Details"]),
            patient=Patient.from_json(json["Patient-Details"]),
            medicines=[Medicine.from_json(m) for m in json["Medicine-Details"]],
            adjudication_decision=json["Adjudication-Decision"],
            **kwargs,
        )

    @override
    def to_json(self) -> Json:
        return {
            "Doctor-Details": self.doctor.to_json(),
            "Patient-Details": self.patient.to_json(),
            "Medicine-Details": [m.to_json() for m in self.medicines],
            "Prescription-Date": self.prescription_date.strftime("%Y-%m-%d"),
            "Adjudication-Decision": self.adjudication_decision,
            "Image-Path": str(
                (
                    storage.get_prescription_path(
                        self.work_name, self.prescription_name
                    )
                    / self.prescription_file.name
                ).absolute()
            ),
        }

    def save(self) -> None:
        """Save data to storage."""
        storage.save(self)


class ProcessPrescription:
    @override
    def __init__(
        self,
        prescription_data: Data,
        prescription_path: Path,
        flow_config_path: Path,
        logs_path: Path,
        start_over: bool = True,
    ) -> None:
        self.logging = Logger(logs_path)
        # self.pr_data = self._collect_prescription_data(prescription_data_path)
        self.pr_data = prescription_data

        self.sample_config_path = copy.copy(flow_config_path)
        if not flow_config_path.exists() or start_over:
            flow_config_path = DEFAULT_FLOW_CONFIG

        self.automation_flow = self._load_flow_from_config(flow_config_path)
        self.ui_action = UIAction(self.logging)

        self.pres_path = prescription_path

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

    def error_return(self, message):
        self.ui_action.alt_hotkey("tab")
        self.logging.error(message)
        self._save_flow_to_config()
        self.logging.save_log()

        return {"error": message}

    def success_return(self, message):
        self.ui_action.alt_hotkey("tab")
        self.logging.info(message)
        self.automation_flow["doc_status"] = True
        self._save_flow_to_config()
        self.logging.save_log()

        return {"success": message}

    def execute(self) -> dict[str, str]:
        try:
            self.logging.info("***** Starting Automation *****")
            self.logging.info(f"Prescription: {self.pres_path}")

            # open kroll software - should be accessible as alt+tab
            self.ui_action.alt_hotkey("tab")

            if self.automation_flow["doc_status"]:
                return self.success_return("document already processed!")

            # [Automation Flow] Step 1
            self.logging.info("Step 1 - Checking if opened windows is Kroll Software")
            step_details = self.automation_flow["step_1"]
            if not step_details["status"]:
                method = getattr(self, step_details["action"], None)
                step_status = method()
                if not step_status and step_details["required"]:
                    return self.error_return(step_details["error_message"])
                step_details["status"] = True
            self.logging.info(f"Step 1 Completed! {step_details['message']}")

            # [Automation Flow] Step 2
            self.logging.info("Step 2 - Collecting Kroll windows coordinates")
            step_details = self.automation_flow["step_2"]
            if not step_details["status"]:
                method = getattr(self, step_details["action"], None)
                step_status = method()
                if not step_status:
                    return self.error_return(step_details["error_message"])
                step_details["status"] = True
            self.logging.info(f"Step 2 Completed! {step_details['message']}")

            # [Automation Flow] Step 3
            self.logging.info("Step 3 - Selecting patient")
            step_details = self.automation_flow["step_3"]
            if not step_details["status"]:
                method = getattr(self, step_details["action"], None)
                step_status = method()
                if not step_status:
                    return self.error_return(step_details["error_message"])
                step_details["status"] = True
            self.logging.info(f"Step 3 Completed! {step_details['message']}")

            # [Automation Flow] Step 4
            self.logging.info("Step 4 - Collecting patient details")
            step_details = self.automation_flow["step_4"]
            if not step_details["status"]:
                method = getattr(self, step_details["action"], None)
                step_status = method()
                if not step_status:
                    return self.error_return(step_details["error_message"])
                step_details["status"] = True
            self.logging.info(f"Step 4 Completed! {step_details['message']}")

            # [Automation Flow] Step 5
            self.logging.info("Step 5 - Select doctor")
            step_details = self.automation_flow["step_5"]
            if not step_details["status"]:
                method = getattr(self, step_details["action"], None)
                step_status = method()
                if not step_status:
                    return self.error_return(step_details["error_message"])
                step_details["status"] = True
            self.logging.info(f"Step 5 Completed! {step_details['message']}")

            rx_pos = 1
            while True:
                # [Automation Flow] Step 6
                self.logging.info("Step 6 - Selecting RX")

                if rx_pos == len(self.pr_data.medicines) + 1:
                    break

                if (
                    str(rx_pos)
                    not in self.automation_flow["step_6"]["rx_status"].keys()
                ):
                    self.automation_flow["step_6"]["rx_status"][str(rx_pos)] = False

                drop_off_screen = self._on_correct_screen(
                    self.drop_off_s_checks, action="f11"
                )
                if not drop_off_screen:
                    return self.error_return("not on correct screen - drop-off screen")

                rx_step_details = self.automation_flow["step_6"]
                if rx_step_details["rx_status"][str(rx_pos)]:
                    rx_pos += 1
                    continue

                rxs_details = self.pr_data.medicines[rx_pos - 1]

                clear_field = False
                pack_size = 0
                if rxs_details.dispense_in_pack_size:
                    self.logging.info("Step 6 - Selecting RX for Pack Size")
                    method = getattr(self, rx_step_details["action"], None)
                    step_status = method(rxs_details, clear_field)
                    if not step_status and rx_step_details["required"]:
                        return self.error_return(rx_step_details["error_message"])

                    # [Automation Flow] Step 7
                    self.logging.info("Step 7 - Collecting Pack Size")
                    step_details = self.automation_flow["step_7"]
                    method = getattr(self, step_details["action"], None)
                    pack_size = method()
                    if pack_size:
                        self.logging.info(
                            f"Found Pack Size: {pack_size} for {rxs_details.name}, "
                            f"{rxs_details.strength}"
                        )
                    else:
                        self.logging.info(
                            f"Unable to find Pack Size for {rxs_details.name}, {rxs_details.name}"
                        )
                        return self.error_return(
                            f"Unable to find Pack Size for {rxs_details.name}, "
                            f"{rxs_details.strength}"
                        )
                    step_details["status"] = True
                    self.logging.info(f"Step 7 Completed! {step_details['message']}")

                # [Automation Flow] Step 8
                self.logging.info("Step 8 - Selecting existed Rx")
                step_details = self.automation_flow["step_8"]
                method = getattr(self, step_details["action"], None)
                rx_existed = method(rxs_details)
                if rx_existed:
                    clear_field = True
                    self.logging.info(
                        f"Found RX {rxs_details.name} in patient's profile"
                    )
                    self._step5__select_doctor()
                step_details["status"] = True
                self.logging.info(f"Step 8 Completed! {step_details['message']}")

                # [Automation Flow] Step 6
                self.logging.info("Step 6 - Selecting RX")
                method = getattr(self, rx_step_details["action"], None)
                step_status = method(rxs_details, clear_field)
                if not step_status:
                    return self.error_return(rx_step_details["error_message"])
                self.logging.info(f"Step 6 Completed! {rx_step_details['message']}")

                # [Automation Flow] Step 9
                self.logging.info("Step 9 - Updating RX details")
                step_details = self.automation_flow["step_9"]
                method = getattr(self, step_details["action"], None)
                step_status = method(rxs_details, pack_size, clear_field)
                if not step_status:
                    return self.error_return(step_details["error_message"])
                step_details["status"] = True
                self.logging.info(f"Step 9 Completed! {step_details['message']}")

                # [Automation Flow] Step 10
                self.logging.info("Step 10 - Uploading Prescription file")
                step_details = self.automation_flow["step_10"]
                method = getattr(self, step_details["action"], None)
                step_status = method()
                if not step_status:
                    return self.error_return(step_details["error_message"])
                step_details["status"] = True
                self.logging.info(f"Step 10 {step_details['message']}")

                # [Post Automation Flow] Save Drug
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
                self.logging.info(
                    f"Saved RX, {rxs_details.name}, {rxs_details.strength}"
                )

                rx_step_details["rx_status"][str(rx_pos)] = True
                rx_pos += 1
                self.logging.info("Step 6 Updates Completed!")

            # [Post Automation Flow] Perform Adjudication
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
                if IS_PRODUCTION:
                    self.ui_action.click_at(px, py)

            self.logging.info("***** Completed Automation *****")
            return self.success_return("process completed")
        except Exception as e:
            self.error_return(str(e))
            raise

    def _step1__on_kroll_screen(self) -> bool:
        step_status = False

        # S2.0: open kroll window and check if it's correct window
        self.ui_action.alt_hotkey("x")
        self.ui_action.sleep(1)

        s_checks = {"1": ["Start Screen", "Counsel Rx"], "2": ["Calendar", "Rx Counts"]}
        start_screen = self._on_correct_screen(s_checks)

        if start_screen:
            step_status = True

        return step_status

    def _step2__update_kroll_coordinates(self) -> bool:
        step_status = False

        search_for = ["Start Screen", "Calendar", "Counsel Rx"]
        search_result = self._find_words_positions(search_for, screen_section="quad_1")

        start_screen_pos = None
        end_screen_x, end_screen_y = None, None
        for word in search_result:
            if word["word"] == "Start Screen" and len(word["positions"]):
                start_screen_pos = word["positions"][0]["pos_details"]["position"]

            if word["word"] == "Calendar" and len(word["positions"]):
                end_screen_x = word["positions"][0]["pos_details"]["position"][0]

            if word["word"] == "Counsel Rx" and len(word["positions"]):
                end_screen_y = word["positions"][0]["pos_details"]["position"][1]

        if start_screen_pos is None:
            return step_status

        step_status = True

        kr_x, kr_y = start_screen_pos
        kr_x = int(kr_x - (0.25 * kr_x))
        kr_y = int(kr_y - (0.20 * kr_y))

        screenshot = self.ui_action.full_screenshot()
        win_width, win_height = screenshot.size

        if end_screen_x:
            win_width = int(end_screen_x - kr_x)
            win_width += int(win_width * 0.05)

        if end_screen_y:
            end_screen_y = end_screen_y * 2
            win_height = int(end_screen_y - kr_y)

        self.kr_size = [win_width, win_height]

        self.ui_action.kr_w = win_width
        self.ui_action.kr_h = win_height

        self.kr_x, self.kr_y = self.ui_action.kr_x, self.ui_action.kr_y = kr_x, kr_y

        self.logging.info(
            f"Kroll window coordinates: {((self.kr_x, self.kr_y), self.kr_size)}"
        )

        return step_status

    def _step3__select_patient(self) -> bool:
        step_status = False

        # search patient using phn
        patient_phn = self.pr_data.patient.phn
        if len(patient_phn):
            self.ui_action.write_text(text=patient_phn)
            self.ui_action.action(action="f3")
            self.ui_action.sleep(0.5)

        patient_profile_screen = self._on_correct_screen(self.patient_profile_s_checks)
        if patient_profile_screen:
            self.logging.info("Found patient using PHN")
            self._handle_pop_ups(search_for=["OK"], screen_section="center_50%")
            step_status = True
            return step_status

        # search patient using name and dob
        self.ui_action.alt_hotkey("x")

        patient_name = self.pr_data.patient.last_name
        patient_dob = self.pr_data.patient.date_of_birth

        if not len(patient_name) and not len(str(patient_dob)):
            self.logging.info("Patient name and dob not available")
            return step_status

        self.ui_action.write_text(text=patient_name)
        self.ui_action.action(action="f3")
        self.ui_action.sleep(0.5)

        s_checks = {
            "1": ["Last Name", "First Name", "Address"],
            "2": ["Calendar", "Copy Patient"],
        }
        patient_list_screen = self._on_correct_screen(s_checks, timeout=2)
        if patient_list_screen:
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
            dob = self.pr_data.patient.date_of_birth
            address = self.pr_data.patient.address
            rc_keys = [l_name, f_name, address, dob, phone]
            record_data = self._record_from_table_data(
                col_checks, rc_keys, screen_section=crop_type, table_data=1
            )

            table_has_values = self._table_has_values(
                record_data["table_data"], col_checks
            )

            if not table_has_values:
                self.logging.info("No records available in patient's list")
                return step_status

            row_data = record_data["record_data"]["row_data"]
            row_pos = []
            for rc in row_data:
                if len(rc["position"]):
                    row_pos = rc["position"]
                    break

            if not len(row_pos):
                self.logging.info("Patient record not found in given list")
                return step_status

            px, py = row_pos
            self.ui_action.double_click_at(px, py)

        patient_profile_screen = self._on_correct_screen(self.patient_profile_s_checks)
        if patient_profile_screen:
            self.logging.info("Found patient using name & dob")
            self._handle_pop_ups(search_for=["OK"], screen_section="center_50%")
            step_status = True
            return step_status

        return step_status

    def _step4__get_patient_details(self):
        step_status = False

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
                if "right_node" in first_value.keys():
                    if len(first_value["right_node"]["position"]):
                        age = re.sub(r"[^0-9]", "", first_value["right_node"]["text"])
                        self.patient_age = int(age)

        self.logging.info(f"Patient is in Nursing Home: {self.patient_nursing}")
        self.logging.info(f"Patient Age: {self.patient_age}")

        step_status = True
        return step_status

    def _step5__select_doctor(self):
        step_status = False

        self.ui_action.action("f11")

        doc_first_name = self.pr_data.doctor.first_name
        doc_last_name = self.pr_data.doctor.last_name

        doc_first_name = (
            doc_first_name[:2] if len(doc_first_name) > 2 else doc_first_name
        )
        doc_last_name = doc_last_name[:3] if len(doc_last_name) > 3 else doc_last_name

        doctor_name = f"{doc_last_name},{doc_first_name}"
        if not len(doctor_name):
            self.logging.info("Doctor name not available")
            return step_status

        self.ui_action.ctrl_hotkey("o")
        self.ui_action.write_text(text=doctor_name, action="enter")

        self.ui_action.sleep(1)
        drop_off_screen = self._on_correct_screen(self.drop_off_s_checks, timeout=1)
        if drop_off_screen:
            self.logging.info("Found doctor directly.")

            step_status = True
            return step_status

        s_checks = {
            "1": ["Last Name", "First Name", "City"],
            "2": ["Insert New Doctor", "Change Columns"],
        }
        doctor_list_screen = self._on_correct_screen(s_checks, timeout=2)
        if not doctor_list_screen:
            self.logging.info("Not on correct screen - doctor's list")
            return step_status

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
            self.logging.info("Doctor's data not available in list")
            return step_status

        row_data = record_data["record_data"]["row_data"]
        row_pos = []
        for rc in row_data:
            if len(rc["position"]):
                row_pos = rc["position"]
                break

        if not len(row_pos):
            self.logging.info("Unable to get the doctor record from available list")
            return step_status

        px, py = row_pos
        self.ui_action.double_click_at(px, py)
        self.logging.info("Found doctor from doctor's list")

        drop_off_screen = self._on_correct_screen(self.drop_off_s_checks, action="f11")
        if drop_off_screen:
            step_status = True
            return step_status

        return step_status

    def _step6__select_rx(self, rxs_details: Medicine, clear_field):
        step_status = False

        self.ui_action.action("f11")

        rx_name = rxs_details.name
        rx_strength = re.sub(r"[^\d\.]", "", rxs_details.strength)
        rx_search = f"{rx_name},{rx_strength}"

        self.ui_action.ctrl_hotkey("d")
        if clear_field:
            self.ui_action.ctrl_hotkey("a")
            self.ui_action.action("backspace")

        self.ui_action.write_text(text=rx_search, action="enter")

        self.ui_action.sleep(0.5)
        drop_off_screen = self._on_correct_screen(self.drop_off_s_checks, timeout=1)
        if drop_off_screen:
            self.logging.info(f"Found RX directly, {rx_search}")

            step_status = True
            return step_status

        s_checks = {
            "1": ["Search Criteria", "BrandName", "Insert"],
            "2": ["Copy Drug", "Show Mixture Search"],
        }
        drug_list_screen = self._on_correct_screen(s_checks, timeout=2)
        if not drug_list_screen:
            return step_status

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

        table_has_values = self._table_has_values(record_data["table_data"], col_checks)

        if table_has_values:
            row_data = record_data["record_data"]["row_data"]
            row_pos = []
            for rc in row_data:
                if len(rc["position"]):
                    row_pos.append(rc["position"])

            if not len(row_pos):
                self.logging.info("Unable to find drug from the list")
                return step_status

            mean_pos = np.mean(np.array(row_pos), axis=0).astype(int)
            px, py = mean_pos
            self.ui_action.double_click_at(px, py)

        else:
            self.logging.info("Searching for alternative drug")
            al_drug_status, al_drug_message = self._select_alternative_drug(rx_search)
            if not al_drug_status:
                self.ui_action.action("esc")
                self.ui_action.action("f11")

                self.logging.info(al_drug_message)
                return step_status

        drop_off_screen = self._on_correct_screen(self.drop_off_s_checks, action="f11")
        if drop_off_screen:
            step_status = True
            return step_status

        return step_status

    def _select_alternative_drug(self, rx_search):
        self.ui_action.ctrl_hotkey("a")
        self.ui_action.action("enter")
        self.ui_action.action("enter")
        self.ui_action.alt_hotkey("g")

        drug_profile_screen = self._on_correct_screen(self.drug_profile_s_checks)
        if not drug_profile_screen:
            return False, f"not able to open drug details, {rx_search}"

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
            return False, f"not able to find any alternative drug using, {rx_search}"

        row_text = {}
        for col_info in table_data["table_data"]:
            if col_info["word"] in ["Unit Cost", "On Hand", "Extra Info"]:
                for row_key in col_info["rows"]:
                    if row_key not in row_text:
                        row_text[row_key] = [col_info["rows"][row_key]["text"]]
                    else:
                        row_text[row_key].append(col_info["rows"][row_key]["text"])

        for row_key in row_text:
            row_text[row_key] = " ".join(row_text[row_key])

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
            self.logging.info(
                f"Alternative Drug: Row with max non-zero value: {max_index}"
            )
            row_pos = []
            for col_info in table_data["table_data"]:
                if len(col_info["rows"][str(max_index)]["position"]):
                    row_pos = col_info["rows"][str(max_index)]["position"]
                    break

            px, py = row_pos
            self.ui_action.click_at(px, py)

        self.ui_action.action("enter")

        return True, ""

    def _step7__get_rx_pack_size(self):
        self.ui_action.action(action="f5")
        self.ui_action.sleep(2)

        # S3.2: collecting patient details
        search_for = ["Pack Size"]
        search_result = self._find_words_positions(
            search_for, screen_section="quad_3", right_node=1
        )

        pack_size = 0
        for word in search_result:
            if word["word"] == "Pack Size" and len(word["positions"]):
                first_value = word["positions"][0]
                if "right_node" in first_value.keys():
                    if len(first_value["right_node"]["position"]):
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
                return pack_size

        return False

    def _step8__select_existed_rx(self, rxs_details: Medicine):
        rx_existed = False
        self.ui_action.action("f3")
        self.ui_action.sleep(1)

        # patient_profile_screen = self._on_correct_screen(self.patient_profile_s_checks)
        # if not patient_profile_screen:
        #     rx_message = "unable to open patient profile"
        #     return rx_existed, rx_message
        self._handle_pop_ups(search_for=["OK"], screen_section="center_50%")

        self.ui_action.shift_hotkey("f3")
        # self.ui_action.sleep(1)

        self.ui_action.alt_hotkey("o")
        self.ui_action.action("f")

        rx_search = f"{rxs_details.name}"
        self.ui_action.write_text(text=rx_search)

        self.ui_action.action("tab")
        self.ui_action.action("tab")
        self.ui_action.action("space")

        # self.ui_action.sleep(0.5)
        self.ui_action.action("y")

        for _ in range(5):
            self.ui_action.action("c")

        drop_off_screen = self._on_correct_screen(self.drop_off_s_checks)
        if drop_off_screen:
            rx_existed = True
            return rx_existed

        drop_off_screen = self._on_correct_screen(self.drop_off_s_checks, action="f11")
        if drop_off_screen:
            return rx_existed

        return rx_existed

    def _step9__rx_usage_update(
        self, rxs_details: Medicine, pack_size, clear_field=False
    ):
        # step_status = False

        if rxs_details.dispense_in_pack_size and pack_size:
            new_disp_qty = float(rxs_details.quantity) / float(pack_size)
            if new_disp_qty % 1 == 0:
                new_disp_qty = max(1, int(new_disp_qty))
            else:
                new_disp_qty = int(float(new_disp_qty)) + 1

            self.logging.info(f"Old Disp QTY: {rxs_details.quantity}")
            quantity = format(new_disp_qty * float(pack_size), ".2f")
        else:
            quantity = rxs_details.quantity

        self.ui_action.ctrl_hotkey("d")

        sig = (
            "1T"
            if not len(rxs_details.sig_instruction)
            else rxs_details.sig_instruction
        )
        if self.patient_age is not False and self.patient_age <= 14:
            sig = sig.replace("TAKE", "GIVE")
        self.logging.info(f"SIG: {sig}")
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
            qty = str(quantity)
            refills = str(rxs_details.refills)
            days = str(rxs_details.days)
            auth_qty = format(float(qty) + float(refills), ".2f")

        self.logging.info(f"DISP QTY: {qty}")
        self.logging.info(f"Refills: {refills}")
        self.logging.info(f"Days: {days}")
        self.logging.info(f"AUTH QTY: {auth_qty}")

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

        step_status = True
        return step_status

    def _step10__upload_pres_file(self):
        step_status = False

        search_for = ["Scan Script Image", "Import Script Image"]
        search_result = self._find_words_positions(
            search_for, screen_section="left_half"
        )

        upload_button = []
        for word in search_result:
            if word["word"] in search_for and len(word["positions"]):
                upload_button = word["positions"][0]["pos_details"]["position"]

        if not len(upload_button):
            return step_status

        self.logging.info(f"Found upload script button @ {upload_button}")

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
            self.ui_action.write_text(
                text=str(self.pres_path.absolute()), action="enter"
            )
            self.ui_action.ctrl_hotkey("s")

            step_status = True
            return step_status
        except Exception:
            return step_status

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
            logger=self.logging,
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
            logger=self.logging,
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
            logger=self.logging,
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
                logger=self.logging,
            )
            res = ui_web_agent.on_correct_screen(s_checks, rt_params)

            if res["on_correct_screen"]:
                on_correct_screen = True
                break

            time_threshold = time.time() - start_time
            if time_threshold > timeout:
                break

        return on_correct_screen

    def _load_flow_from_config(self, flow_config_path):
        if os.path.exists(flow_config_path):
            with open(flow_config_path) as yml_file:
                config = yaml.safe_load(yml_file)
                self.logging.info(
                    f"Automation flow loaded successfully from, {flow_config_path}"
                )
                return config
        else:
            return False

    def _save_flow_to_config(self):
        with open(self.sample_config_path, "w") as yml_file:
            yaml.dump(self.automation_flow, yml_file)
        self.logging.info(
            f"Configuration updated and saved @ {self.sample_config_path}"
        )


def send(data: Data) -> None:
    """Send data to Kroll.

    :param data: Data to send
    :raise: KrollError if sending data fails
    """
    # ruff: noqa: ERA001
    # return print(data)

    storage_path = storage.get_prescription_path(data.work_name, data.prescription_name)
    flow_config_path = storage_path / "automation_flow_config.yml"
    logs_path = storage_path / "logs.log"

    data.save()

    result = ProcessPrescription(
        data,
        storage_path,
        flow_config_path,
        logs_path,
        data.start_over,
    ).execute()

    if "error" in result:
        raise KrollError(result["error"])


__all__ = [
    "Data",
    "Doctor",
    "Medicine",
    "Patient",
    "send",
]
