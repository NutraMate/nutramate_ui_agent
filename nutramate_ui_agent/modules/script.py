import os
import re
import time
import json
import logging
import traceback

import numpy as np

from .ui_action import UIAction
from .ui_analysis import UIAnalysis


class ProcessPrescription:

    def __init__(self, prescription_path, prescription_data_path):
        self.pr_data = self._collect_prescription_data(prescription_data_path)
        if not self.pr_data:
            logging.info(f"Unable to load Prescription data")
            exit()

        self.ui_action = UIAction()

        self.pres_path = prescription_path
        self.script_image_pos = None
        self.patient_age = False
        self.patient_nursing = False

        self.kr_x, self.kr_y = 0, 0
        self.kr_size = []

        self.drop_off_s_checks = {
            "1": ["Import Script Image", "Scan Script"],
            "2": ["Patient Profile", "Drop-off"],
            "3": ["Clear All"]
        }

        self.patient_profile_s_checks = {
            "1": ["Quick Code"],
            "2": ["Profile", "Rxs"],
            "4": ["View", "Credit Cards"]
        }

        self.drug_profile_s_checks = {
            "1": ["Strength", "Form", "Roue"],
            "2": ["Order Drug", "Receive Drug"],
            "3": ["Drug Formulary", "Cancel"]
        }

    def error_return(self, message):
        self.ui_action.alt_hotkey("tab")
        logging.error(message)
        return {
            "error": message
        }

    def success_return(self, message):
        self.ui_action.alt_hotkey("tab")
        logging.info(message)
        return {
            "success": message
        }

    def _update_kroll_coordinates(self):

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
        search_result = self._find_words_positions(search_for, screen_section="right_half")

        end_screen_x, end_screen_y = None, None
        for word in search_result:
            if word["word"] == "Calendar" and len(word["positions"]):
                end_screen_x = word["positions"][0]['pos_details']['position'][0]

            if word["word"] == "PIP" and len(word["positions"]):
                end_screen_y = word["positions"][0]['pos_details']['position'][1]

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

        logging.info(f"Kroll window coordinates: {((self.kr_x, self.kr_y), self.kr_size)}")
        # print(f"Kroll window coordinates: {((self.kr_x, self.kr_y), self.kr_size)}")

    def execute(self):

        try:

            logging.info("***** Starting Automation *****")
            logging.info(f"Prescription: {self.pres_path}")

            # S1.0: open kroll software - should be accessible as alt+tab
            self.ui_action.alt_hotkey("tab")

            # S2.0: open kroll window and check if it's correct window
            self.ui_action.alt_hotkey("x")
            self.ui_action.sleep(1)

            s_checks = {
                "1": ["Start Screen", "Counsel Rx"],
                "2": ["Calendar", "Rx Counts"]
            }
            start_screen = self._on_correct_screen(s_checks)
            if not start_screen:
                return self.error_return("not able to find correct window - TELUS")
            logging.info(f"Found Kroll window")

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
            search_result = self._find_words_positions(search_for, screen_section="left_half", right_node=1)

            # check if patient is in nursing or not and patient's age
            for word in search_result:
                if word["word"] == "Ward" and len(word["positions"]):
                    self.patient_nursing = True

                if word["word"] == "Age" and len(word["positions"]):
                    first_value = word["positions"][0]
                    if "right_node" in first_value.keys():
                        if len(first_value["right_node"]["position"]):
                            age = re.sub(r'[^0-9]', '', first_value["right_node"]["text"])
                            self.patient_age = int(age)

            logging.info(f"Patient is in Nursing Home: {self.patient_nursing}")
            # print(f"Patient is in Nursing Home: {self.patient_nursing}")

            logging.info(f"Patient Age: {self.patient_age}")
            # print(f"Patient Age: {self.patient_age}")

            # S3.3: move to drop off and check if on correct screen & Upload Prescription First
            drop_off_screen = self._on_correct_screen(self.drop_off_s_checks, action="f11")
            if not drop_off_screen:
                return self.error_return("unable to load drop-off screen")

            logging.info(f"Moved from patient profile to drop-off screen")

            # S4: search and select doctor
            doctor_found, doctor_message = self._select_doctor()
            if not doctor_found:
                return self.error_return(doctor_message)

            # S5: fill prescription details:
            for rxs_details in self.pr_data["Medicine-Details"]:

                if not len(rxs_details["Name"]):
                    continue

                # selecting latest rx
                clear_field = False
                rxs_fill_status, rx_message = self._select_rx(rxs_details, clear_field)
                if not rxs_fill_status:
                    return self.error_return(f"{rx_message}")

                # getting pack size only if needed
                pack_size = 0
                if rxs_details['Disp_In_Pack_Size']:
                    pack_size, pack_size_message = self._rx_pack_size()

                    if pack_size:
                        logging.info(f"Found Pack Size: {pack_size} for {rxs_details['Name']}, "
                                     f"{rxs_details['Strength']}")
                    else:
                        logging.info(
                            f"Unable to find Pack Size for {rxs_details['Name']}, {rxs_details['Strength']}")
                        return self.error_return(f"Unable to find Pack Size for {rxs_details['Name']}, "
                                                 f"{rxs_details['Strength']}")

                print(pack_size)
                # copy rx to new if already existed in patient's profile
                rx_existed, rx_message = self._select_existed_rx(rxs_details)
                if len(rx_message):
                    return self.error_return(rx_message)

                if rx_existed:
                    clear_field = True
                    logging.info(f"Found RX {rxs_details["Name"]} in patient's profile")
                    # print(f"Found RX {rxs_details["Name"]} in patient's profile")
                    self._select_doctor()

                # selecting latest rx
                rxs_fill_status, rx_message = self._select_rx(rxs_details, clear_field)
                if not rxs_fill_status:
                    return self.error_return(f"{rx_message}")

                # update the drug usage with latest details
                self._rx_usage_update(rxs_details, pack_size, clear_field)
                logging.info("Updated RX usage details")

                # upload prescription file
                upload_status, upload_message = self._upload_pres_file()
                if not upload_status:
                    return self.error_return(upload_message)
                logging.info("Uploaded prescription copy")

                drop_off_s_mini_checks = {
                    "2": ["Patient Profile", "Drop-off"],
                    "3": ["Clear All"]
                }
                drop_off_screen = self._on_correct_screen(drop_off_s_mini_checks, action="f11")
                if not drop_off_screen:
                    return self.error_return(f"not on correct screen - drop-off screen")

                self.ui_action.ctrl_hotkey("d")
                self.ui_action.ctrl_hotkey("s")
                logging.info(f"Saved RX, {rxs_details['Name']}, {rxs_details['Strength']}")

            # S7: click on fill-now
            # self.ui_action.ctrl_hotkey("f")

            jd_call = self.pr_data["Judication-Decision"]
            if jd_call != "Ignore":
                self.ui_action.sleep(1)

                search_for = [jd_call]
                search_result = self._find_words_positions(search_for, screen_section="quad_4")

                jd_button_pos = []
                for word in search_result:
                    if word["word"] in jd_call and len(word["positions"]):
                        jd_button_pos = word["positions"][0]["pos_details"]["position"]

                if not len(jd_button_pos):
                    return self.error_return(f"Unable to find button {jd_call}")

                px, py = jd_button_pos
                self.ui_action.move_cursor_at(px, py)
                # self.ui_action.click_at(px, py)

            logging.info("***** Completed Automation *****")
            return self.success_return("process completed")
        except Exception as e:
            tb = traceback.format_exc()
            class_name = self.__class__.__name__
            func_name = traceback.extract_tb(e.__traceback__)[-1][2]

            error_message = {
                "error": str(e),
                "class": class_name,
                "function": func_name,
                "traceback": tb  # Optional: Include full traceback in the response for debugging
            }

            return self.error_return(error_message)

    def _select_patient(self):
        # search patient using phn
        patient_phn = self.pr_data["Patient-Details"]["PHN"]
        if len(patient_phn):
            self.ui_action.write_text(text=patient_phn)
            self.ui_action.action(action="f3")
            self.ui_action.sleep(0.5)

        patient_profile_screen = self._on_correct_screen(self.patient_profile_s_checks)
        if patient_profile_screen:
            logging.info("Found patient using PHN")
            return True, "found patient"

        # search patient using name and dob
        self.ui_action.alt_hotkey("x")

        patient_name = self.pr_data["Patient-Details"]["Last-Name"]
        patient_dob = self.pr_data["Patient-Details"]["DOB"]

        if not len(patient_name) and not len(patient_dob):
            return False, "patient name and dob, not available"

        self.ui_action.write_text(text=patient_name)
        self.ui_action.action(action="f3")
        self.ui_action.sleep(0.5)

        s_checks = {
            "1": ["Last Name", "First Name", "Address"],
            "2": ["Calendar", "Copy Patient"]
        }
        patient_list_screen = self._on_correct_screen(s_checks, timeout=2)
        if not patient_list_screen:
            return False, "not on correct screen - patient's list"

        crop_type = "upper_half"
        col_checks = ["Last Name", "First Name", "Address", "City", "Birth", "Age", "Phone"]
        l_name = self.pr_data["Patient-Details"]["Last-Name"]
        f_name = self.pr_data["Patient-Details"]["First-Name"]
        phone = self.pr_data["Patient-Details"]["Phone"]
        dob = self.pr_data["Patient-Details"]["DOB"]
        address = self.pr_data["Patient-Details"]["Address"]
        rc_keys = [l_name, f_name, address, dob, phone]
        record_data = self._record_from_table_data(col_checks, rc_keys, screen_section=crop_type, table_data=1)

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
            logging.info("Found patient using name & dob")
            return True, "found patient"

        return False, "sorry, something went wrong"

    def _select_doctor(self):
        doc_first_name = self.pr_data["Doctor-Details"]["First-Name"]
        doc_last_name = self.pr_data["Doctor-Details"]["Last-Name"]

        doc_first_name = doc_first_name[:2] if len(doc_first_name) > 2 else doc_first_name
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
            "2": ["Insert New Doctor", "Change Columns"]
        }
        doctor_list_screen = self._on_correct_screen(s_checks, timeout=2)
        if not doctor_list_screen:
            return False, "not on correct screen - doctor's list"

        crop_type = "upper_half"
        col_checks = ["Last Name", "First Name", "City", "Prov", "Phone"]
        l_name = self.pr_data["Doctor-Details"]["Last-Name"]
        f_name = self.pr_data["Doctor-Details"]["First-Name"]
        phone = self.pr_data["Doctor-Details"]["Phone"]
        address = self.pr_data["Doctor-Details"]["Address"]
        rc_keys = [l_name, f_name, address, phone]
        record_data = self._record_from_table_data(col_checks, rc_keys, screen_section=crop_type, table_data=1)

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

    def _select_rx(self, rxs_details, clear_field):

        self.ui_action.action("f11")

        rx_name = rxs_details["Name"]
        rx_strength = re.sub(r'\D', '', rxs_details["Strength"])
        rx_search = f'{rx_name},{rx_strength}'

        self.ui_action.ctrl_hotkey("d")
        if clear_field:
            self.ui_action.ctrl_hotkey("a")
            self.ui_action.action("backspace")

        self.ui_action.write_text(text=rx_search, action="enter")

        self.ui_action.sleep(0.5)
        drop_off_screen = self._on_correct_screen(self.drop_off_s_checks, timeout=1)
        if drop_off_screen:
            logging.info(f"Found RX directly, {rx_search}")
            return True, f"found rx directly, {rx_search}"

        s_checks = {
            "1": ["Search Criteria", "BrandName", "Insert"],
            "2": ["Copy Drug", "Show Mixture Search"]
        }
        drug_list_screen = self._on_correct_screen(s_checks, timeout=2)
        if not drug_list_screen:
            return False, "not on correct screen - drug's list"

        crop_type = "upper_half"
        col_checks = ["BrandName", "GenericName", "Strength", "On Hand", "Pack Size", "DIN", "Form"]

        rx_form = rxs_details["Form"]
        rc_keys = [rx_name, rx_strength, rx_form]
        record_data = self._record_from_table_data(col_checks, rc_keys, screen_section=crop_type, table_data=1)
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
        col_checks = ["DIN", "Drug", "Manufacturer", "Unit Cost", "On Hand", "Extra Info"]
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

        for row_key in row_text:
            row_text[row_key] = " ".join(row_text[row_key])

        on_hand_data = {
            key: int(float(re.findall(r'\d+(?:\.\d+)?', text)[-1]))
            if re.findall(r'\d+(?:\.\d+)?', text) else 0 for key, text in row_text.items()
        }

        values = np.array(list(on_hand_data.values()))
        keys = np.array(list(on_hand_data.keys()))
        max_value = np.max(values)

        if max_value > 0:
            max_index = keys[np.argmax(values)]
            logging.info(f"Alternative Drug: Row with max non-zero value: {max_index}")
            row_pos = []
            for col_info in table_data["table_data"]:

                if len(col_info["rows"][str(max_index)]["position"]):
                    row_pos = col_info["rows"][str(max_index)]["position"]
                    break

            px, py = row_pos
            self.ui_action.click_at(px, py)

        self.ui_action.action("enter")

        return True, ""

    def _select_existed_rx(self, rxs_details):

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

        rx_search = f'{rxs_details["Name"]}'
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

    def _rx_pack_size(self):
        self.ui_action.action(action="f5")

        drug_profile_screen = self._on_correct_screen(self.drug_profile_s_checks)
        if not drug_profile_screen:
            return False, f"not on correct screen - drug details"

        # S3.2: collecting patient details
        search_for = ["Pack Size"]
        search_result = self._find_words_positions(search_for, screen_section="quad_3", right_node=1)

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
            drop_off_screen = self._on_correct_screen(self.drop_off_s_checks, action="f11")
            if drop_off_screen:
                return True, f"moved from patient drug details to drop-off"

        return False, "unable to find pack size"

    def _rx_usage_update(self, rxs_details, pack_size, clear_field=False):

        if rxs_details["Disp_In_Pack_Size"] and pack_size:
            new_disp_qty = float(rxs_details["Quantity"])/float(pack_size)
            if new_disp_qty % 1 == 0:
                new_disp_qty = max(1, int(new_disp_qty))
            else:
                new_disp_qty = int(float(new_disp_qty)) + 1

            logging.info(f"Old Disp QTY: {rxs_details['Quantity']}")
            rxs_details["Quantity"] = format(new_disp_qty * float(pack_size), ".2f")

        self.ui_action.ctrl_hotkey("d")

        sig = "1T" if not len(rxs_details["Sig-Instruction"]) else rxs_details["Sig-Instruction"]
        if self.patient_age is not False and self.patient_age <= 14:
            sig = sig.replace("TAKE", "GIVE")
        logging.info(f"SIG: {sig}")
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
            qty = "1" if not len(rxs_details["Quantity"]) else rxs_details["Quantity"]
            refills = "0" if not len(rxs_details["Refills"]) else rxs_details["Refills"]
            days = "1" if not len(rxs_details["Days"]) else rxs_details["Days"]
            auth_qty = format(float(qty)+float(refills), ".2f")

        logging.info(f"DISP QTY: {qty}")
        logging.info(f"Refills: {refills}")
        logging.info(f"Days: {days}")
        logging.info(f"AUTH QTY: {auth_qty}")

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
            search_result = self._find_words_positions(search_for, screen_section="quad_4")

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

    def _upload_pres_file(self):

        search_for = ["Scan Script Image", "Import Script Image"]
        search_result = self._find_words_positions(search_for, screen_section="left_half")

        upload_button = []
        for word in search_result:
            if word["word"] in search_for and len(word["positions"]):
                upload_button = word["positions"][0]["pos_details"]["position"]

        if not len(upload_button):
            return False, "unable to find button to upload script image"

        logging.info(f"Found upload script button @ {upload_button}")

        script_x, script_y = upload_button
        self.ui_action.click_at(script_x, script_y)

        try:
            self._handle_pop_ups(search_for=["Cancel"], screen_section="lower_half", timeout=30, sleep=3)
            self._handle_pop_ups(search_for=["OK"], screen_section="full", timeout=30, sleep=3)

            self.ui_action.ctrl_hotkey("l")
            self.ui_action.action("o")

            self.ui_action.sleep(1)
            self.ui_action.write_text(text=self.pres_path, action="enter")
            self.ui_action.ctrl_hotkey("s")

            return True, ""
        except Exception as e:

            return False, e

    def _handle_pop_ups(self, search_for, screen_section, timeout=10, sleep=0.5):
        start_time = time.time()
        while True:
            self.ui_action.sleep(sleep)
            search_result = self._find_words_positions(search_for, screen_section=screen_section)
            print(search_result)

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

    def _find_words_positions(self, search_for, screen_section="full", screen_data=0, right_node=0):

        win_corr = [self.kr_x, self.kr_y]
        rt_params = {
            "screen_data": screen_data,
            "right_node": right_node
        }

        screenshot = self.ui_action.full_screenshot()
        ui_web_agent = UIAnalysis(screenshot, win_corr=win_corr, win_size=self.kr_size, screen_section=screen_section)
        res = ui_web_agent.find_words_positions(search_for, rt_params)

        search_result = []
        for s_word in search_for:
            for word in res["words_positions"]:
                if word["word"] == s_word:
                    search_result.append(word)

        return search_result

    def _extract_table_data(self, col_checks, screen_section="full"):

        win_corr = [self.kr_x, self.kr_y]
        rt_params = {}

        screenshot = self.ui_action.full_screenshot()
        ui_web_agent = UIAnalysis(screenshot, win_corr=win_corr, win_size=self.kr_size, screen_section=screen_section)
        res = ui_web_agent.extract_table_data(col_checks, rt_params)

        return res

    def _record_from_table_data(self, col_checks, rc_keys, screen_section="full", table_data=0):

        win_corr = [self.kr_x, self.kr_y]
        rt_params = {
            "table_data": table_data
        }

        screenshot = self.ui_action.full_screenshot()
        ui_web_agent = UIAnalysis(screenshot, win_corr=win_corr, win_size=self.kr_size, screen_section=screen_section)
        res = ui_web_agent.record_from_table_data(col_checks, rc_keys, rt_params)

        return res

    @staticmethod
    def _table_has_values(table_data, col_checks):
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

    def _on_correct_screen(self, s_checks, screen_section="full", timeout=5, action=None):

        win_corr = [self.kr_x, self.kr_y]
        rt_params = {}

        start_time = time.time()
        on_correct_screen = False

        while True:

            if action == "f11":
                self.ui_action.action(action="f11")
                self.ui_action.sleep(0.5)

            screenshot = self.ui_action.full_screenshot()
            ui_web_agent = UIAnalysis(screenshot, win_corr=win_corr, win_size=self.kr_size,
                                      screen_section=screen_section)
            res = ui_web_agent.on_correct_screen(s_checks, rt_params)

            if res["on_correct_screen"]:
                on_correct_screen = True
                break

            time_threshold = time.time() - start_time
            if time_threshold > timeout:
                break

        return on_correct_screen

    @staticmethod
    def _collect_prescription_data(prescription_path):
        if os.path.exists(prescription_path):
            with open(prescription_path, 'r') as json_file:
                data = json.load(json_file)
                logging.info(f"Prescription data loaded successfully from, {prescription_path}")
                return data
        else:
            return False
