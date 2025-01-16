import os
import re
import io
import json
import time
import logging
import requests
import traceback

import numpy as np
import pandas as pd

from datetime import datetime
from dotenv import load_dotenv
from fuzzywuzzy import fuzz


load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def get_ocr(image, section="full"):
    image_io = io.BytesIO()
    image.save(image_io, format='JPEG')
    image_io.seek(0)

    url = os.getenv('OCR_UTILITY')
    files = {
        'image_file': ('image.jpg', image_io, 'image/jpeg'),
    }
    data = {
        'section': section
    }

    response = requests.post(url, files=files, data=data)
    try:
        if response.status_code == 201:
            ocr_df = pd.DataFrame.from_dict(response.json(), orient='index')
            return ocr_df
        else:
            logging.info(f"Issue in AWS OCR")
            logging.info(response.json())
            return pd.DataFrame()
    except Exception:
        return pd.DataFrame()


class ProcessPrescription:

    def __init__(self, prescription_path, prescription_data_path, ui_agent_obj):
        self.pr_data = self._collect_prescription_data(prescription_data_path)
        if not self.pr_data:
            logging.info(f"Unable to load Prescription data")
            exit()

        self.ui_agent = ui_agent_obj

        self.pres_path = prescription_path
        self.script_image_pos = None
        self.patient_age = False
        self.patient_nursing = False

        self.kr_x, self.kr_y = 0, 0
        self.kr_coors = {
            "full": (0, 0),
            "upper_half": (0, 0),
            "lower_half": (0, 0),
            "left_half": (0, 0),
            "right_half": (0, 0),
            "quad_1": (0, 0),
            "quad_2": (0, 0),
            "quad_3": (0, 0),
            "quad_4": (0, 0),
        }

    def error_return(self, message):
        self.ui_agent.alt_hotkey("tab")
        logging.error(message)
        return {
            "error": message
        }

    def success_return(self, message):
        self.ui_agent.alt_hotkey("tab")
        logging.info(message)
        return {
            "success": message
        }

    def _get_kroll_coordinates(self, telus_window_pos):

        kr_x, kr_y = telus_window_pos
        kr_x = int(kr_x - (0.15 * kr_x))
        kr_y = int(kr_y - (0.03 * kr_y))
        self.kr_x, self.kr_y = self.ui_agent.kr_x, self.ui_agent.kr_y = kr_x, kr_y
        kr_xx, kr_yy = self.ui_agent.s_width - kr_x, self.ui_agent.s_height - kr_y
        self.ui_agent.kr_w = kr_xx - kr_x
        self.ui_agent.kr_h = kr_yy - kr_y

        self.kr_coors["full"] = self.kr_coors["upper_half"] = self.kr_coors["left_half"] = self.kr_coors["quad_1"] = \
            (kr_x, kr_y)

        q2_kr_x = int((kr_x + kr_xx) / 2)
        self.kr_coors["right_half"] = self.kr_coors["quad_2"] = (q2_kr_x, kr_y)

        q3_kr_y = int((kr_y + kr_yy) / 2)
        self.kr_coors["lower_half"] = self.kr_coors["quad_3"] = (kr_x, q3_kr_y)

        self.kr_coors["quad_4"] = (q2_kr_x, q3_kr_y)

        logging.info(f"Kroll window coordinates: {((kr_x, kr_y), (kr_xx, kr_yy))}")
        logging.info(f"Kroll windows parts: {self.kr_coors}")

    def _analyze_drop_off(self, file_uploaded=False):

        if file_uploaded:
            crop_type = "quad_3"
            search_for = "clear all"
        else:
            crop_type = "left_half"
            search_for = "import script image"

        # get import script image pos
        screen_details, import_btn_rc, import_btn_pos = self._find_in_screen(search_for, screen_section=crop_type)
        if not import_btn_rc.empty:
            return_message = "import"
        else:
            if file_uploaded:
                return False, "not on drop-off page"

            search_for = "scan script"
            screen_details, import_btn_rc, import_btn_pos = self._find_in_screen(search_for, screen_data=screen_details)

            if not import_btn_rc.empty:
                return_message = "scan"
            else:
                return False, "unable to find button 'import script image'"

        if not file_uploaded:
            self.script_image_pos = import_btn_pos

        return True, return_message

    def execute(self):

        try:

            logging.info("***** Starting Automation *****")
            logging.info(f"Prescription: {self.pres_path}")

            # S1.0: open software
            self.ui_agent.alt_hotkey("tab")

            # S2.0: open kroll window and check if it's correct window
            timeout = 5
            start_time = time.time()
            while True:
                self.ui_agent.alt_hotkey("x")
                self.ui_agent.sleep(1)

                search_for = "start screen"
                screen_details, search_rc, search_pos = self._find_in_screen(
                    search_for, screen_section="quad_1", window_type="full"
                )
                if search_rc.empty:
                    step_failure = True
                else:
                    step_failure = False
                    break

                time_threshold = time.time() - start_time
                if time_threshold > timeout:
                    break

            if step_failure:
                return self.error_return("not able to find correct window - TELUS")
            logging.info(f"Found Kroll window")

            # S2.1: Get Kroll Window Screen
            self._get_kroll_coordinates(search_pos)

            # S3.0: search and select patient
            patient_found, patient_message = self._select_patient()
            if not patient_found:
                return self.error_return(patient_message)

            self.ui_agent.sleep(2)
            self.ui_agent.action(action="f3")

            # S3.1: check if patient data loaded
            crop_type = "right_half"
            search_for = "view"
            patient_page = self._check_kroll_page(crop_type, search_for)
            if not patient_page:
                return self.error_return("Unable to load patient information")
            logging.info("Patient profile loaded")

            # S3.2: check if any pop up window
            crop_type = "lower_half"
            search_for = "o k"
            timeout = 10
            start_time = time.time()
            while True:
                self.ui_agent.sleep(1)
                screen_details, ok_button_rc, ok_button_pos = self._find_in_screen(search_for, screen_section=crop_type)
                if ok_button_rc.empty:
                    break

                px, py = ok_button_pos
                self.ui_agent.click_at(px, py)

                time_threshold = time.time() - start_time
                if time_threshold > timeout:
                    break

            # S3.2: check if patient is in nursing or not
            self.ui_agent.sleep(1)
            crop_type = "quad_3"
            search_for = "ward"
            screen_details, nh_rc, _ = self._find_in_screen(search_for, screen_section=crop_type)
            if not nh_rc.empty:
                self.patient_nursing = True
            logging.info(f"Patient is in Nursing Home: {self.patient_nursing}")

            # S3.2: check if patient is in nursing or not
            self.ui_agent.sleep(1)
            crop_type = "quad_2"
            search_for = "age"
            screen_details, age_rc, _ = self._find_in_screen(search_for, screen_section=crop_type)
            if not age_rc.empty:
                age_val = screen_details.iloc[age_rc["sd_ix"]]
                age_val = ''.join(re.findall(r'\d', age_val["txt"]))
                self.patient_age = int(age_val)
            logging.info(f"Patient Age: {self.patient_age}")

            # S3.3: move to drop off and check if on correct screen & Upload Prescription First
            drop_off_screen, drop_off_message = self._on_drop_off_page(timeout=10)
            if not drop_off_screen:
                return self.error_return(drop_off_message)
            logging.info(f"Moved from patient profile to drop-off screen")

            # S4: search and select doctor
            doctor_found, doctor_message = self._select_doctor()
            self.ui_agent.sleep(1)
            if not doctor_found:
                return self.error_return(doctor_message)

            drop_off_screen, drop_off_message = self._on_drop_off_page(file_uploaded=True)
            if not drop_off_screen:
                return self.error_return(drop_off_message)
            logging.info(f"Moved from doctor's profile (after doctor's list) to drop-off screen")

            # S5: fill prescription details:
            for rxs_details in self.pr_data["Medicine-Details"]:

                if not len(rxs_details["Name"]):
                    continue

                # select existed rx, if existed copy to new
                rx_existed, rx_message = self._select_existed_rx(rxs_details)
                if "genericname" in rx_message:
                    return self.error_return(rx_message)

                clear_field = False
                if rx_existed:
                    clear_field = True
                    logging.info(f"Found RX {rxs_details["Name"]} in patient's profile")

                    self._select_doctor()
                    drop_off_screen, drop_off_message = self._on_drop_off_page(file_uploaded=True)
                    if not drop_off_screen:
                        return self.error_return(drop_off_message)
                    logging.info(f"Moved from doctor's profile (after doctor's list) to drop-off screen")

                    # self._rx_usage_update(rxs_details, clear_field=True)

                # selecting latest rx
                rxs_fill_status, rx_message = self._select_rx(rxs_details)
                if not rxs_fill_status:
                    return self.error_return(f"{rx_message} for {rxs_details['Name']}, {rxs_details['Strength']}")

                drop_off_screen, drop_off_message = self._on_drop_off_page(file_uploaded=True)
                if not drop_off_screen:
                    return self.error_return(drop_off_message)
                logging.info(f"Moved from RX selection to drop-off screen")

                pack_size = 0
                if rxs_details['Disp_In_Pack_Size']:
                    pack_size, pack_size_message = self._rx_pack_size()

                    if pack_size:
                        logging.info(
                            f"Found Pack Size: {pack_size} for {rxs_details['Name']}, {rxs_details['Strength']}"
                        )
                    else:
                        logging.info(
                            f"Unable to find Pack Size for {rxs_details['Name']}, {rxs_details['Strength']}"
                        )

                    drop_off_screen, drop_off_message = self._on_drop_off_page(file_uploaded=True)
                    if not drop_off_screen:
                        return self.error_return(drop_off_message)

                self._rx_usage_update(rxs_details, pack_size, clear_field)
                logging.info("Updated RX usage details")
                self._upload_pres_file()
                logging.info("Uploaded prescription copy")

                self.ui_agent.sleep(1)
                self.ui_agent.ctrl_hotkey("d")
                self.ui_agent.ctrl_hotkey("s")
                logging.info(f"Saved RX, {rxs_details['Name']}, {rxs_details['Strength']}")

            # S7: click on fill-now
            # self.ui_agent.ctrl_hotkey("f")

            jd_call = self.pr_data["Judication-Decision"]
            if jd_call != "Ignore":
                self.ui_agent.sleep(1)
                crop_type = "quad_4"
                search_for = jd_call

                screen_details, jd_button_rc, jd_button_pos = self._find_in_screen(search_for, screen_section=crop_type)
                if jd_button_rc.empty:
                    return self.error_return(f"Unable to find button {jd_call}")

                px, py = jd_button_pos
                # self.ui_agent.click_at(px, py)
                self.ui_agent.move_cursor_at(px, py)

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
        # press f3 for patient search
        self.ui_agent.action(action="f3")

        # search patient using phn
        patient_phn = self.pr_data["Patient-Details"]["PHN"]
        if len(patient_phn):
            self.ui_agent.write_text(text=patient_phn, action="enter")
            self.ui_agent.sleep(0.5)

        crop_type = "upper_half"
        search_for = "last name"
        screen_details, patient_dob_col, _ = self._find_in_screen(search_for, screen_section=crop_type)

        patient_dob_ix = patient_dob_col["bw_ix"]

        if len(patient_phn) and patient_dob_ix != -1:
            patient_val = screen_details.iloc[patient_dob_ix]

            vertical_diff = ((patient_val["y"] - patient_dob_col["yy"]) /
                             (patient_dob_col["yy"] - patient_dob_col["y"]))
            logging.info(f"Patient Vertical Difference: {vertical_diff}")
            if vertical_diff < 1:
                self.ui_agent.action(action="1")
                self.ui_agent.action(action="enter")
                self.ui_agent.action(action="f11")

                logging.info("Found patient using PHN")
                return True, "found patient"

        y, xx, yy = patient_dob_col["y"], patient_dob_col["xx"], patient_dob_col["yy"]
        h = int(yy - y)
        px, py = xx, int(y - h)
        px += self.kr_coors[crop_type][0]
        py += self.kr_coors[crop_type][1]
        self.ui_agent.double_click_at(px, py)

        # search patient using name and dob
        patient_name = self.pr_data["Patient-Details"]["Last-Name"]
        patient_dob = self.pr_data["Patient-Details"]["DOB"]

        if not len(patient_name) and not len(patient_dob):
            return False, "patient name and dob, not available"

        self.ui_agent.write_text(text=patient_name, action="enter")
        self.ui_agent.sleep(0.5)

        search_for = "birth"
        screen_details, patient_dob_col, _ = self._find_in_screen(search_for, screen_section=crop_type)

        if patient_dob_col.empty:
            return False, "unable to find birth column in search list"

        patient_dob_ix = patient_dob_col["bw_ix"]

        patient_record = pd.Series()
        while True:
            if patient_dob_ix == -1:
                break

            dob_record = screen_details.iloc[patient_dob_ix]
            dob_value = dob_record["txt"]

            try:
                l_dob = datetime.strptime(patient_dob, "%Y-%m-%d")
                r_dob = datetime.strptime(dob_value, "%d/%m/%Y")
                same_dob = l_dob == r_dob
                logging.info(f"Comparing Date: {l_dob}, {r_dob}, {same_dob}")
            except ValueError:
                logging.info(f"Comparing Date Error: {patient_dob}, {dob_value}")
                patient_dob_ix = dob_record["bw_ix"]
                continue

            if same_dob:
                patient_record = dob_record
                break

            patient_dob_ix = dob_record["bw_ix"]

        if patient_record.empty:
            return False, f"no patient found with details {patient_name}, {patient_dob}"

        logging.info(f"Patient Found: {patient_name} ({patient_record["txt"]})")
        px = int((patient_record["x"] + patient_record["xx"]) / 2)
        py = int((patient_record["y"] + patient_record["yy"]) / 2)
        px += self.kr_coors[crop_type][0]
        py += self.kr_coors[crop_type][1]
        self.ui_agent.double_click_at(px, py)

        logging.info("Found patient using name & dob")
        return True, "found patient"

    def _select_doctor(self):
        doc_first_name = self.pr_data["Doctor-Details"]["First-Name"]
        doc_last_name = self.pr_data["Doctor-Details"]["Last-Name"]

        doc_first_name = doc_first_name[:2] if len(doc_first_name) > 2 else doc_first_name
        doc_last_name = doc_last_name[:3] if len(doc_last_name) > 3 else doc_last_name

        doctor_name = f"{doc_last_name},{doc_first_name}"
        if not len(doctor_name):
            return False, "doctor's name detail not available"

        self.ui_agent.ctrl_hotkey("o")
        self.ui_agent.write_text(text=doctor_name, action="enter")
        self.ui_agent.sleep(1)

        drop_off_status, drop_off_message = self._analyze_drop_off(file_uploaded=True)
        if drop_off_status:
            logging.info(f"Found doctor directly, {doctor_name}")
            return True, ""

        crop_type = "upper_half"
        search_for = "prov"
        screen_details, doctor_prov_col, _ = self._find_in_screen(search_for, screen_section=crop_type)

        if doctor_prov_col.empty:
            return False, f"unable to find {search_for} in doctor's list"

        doctor_prov_val_ix = doctor_prov_col["bw_ix"]

        doctor_rc_lines = []
        while True:

            doctor_prov_val = screen_details.iloc[doctor_prov_val_ix]

            if doctor_prov_val["bw_ix"] == -1:
                break

            left_word_ix = doctor_prov_val_ix
            line_words = []
            for _ in range(0, 3):
                left_word = screen_details[screen_details["sd_ix"] == int(left_word_ix)]
                if left_word.empty:
                    break
                left_word_ix = left_word.index.to_list()[0]
                line_words.append(left_word["txt"][0])

            line_words = line_words[::-1]

            right_word = screen_details.iloc[doctor_prov_val["sd_ix"]]
            line_words.append(right_word["txt"])
            doctor_line = " ".join(line_words)
            doctor_rc_lines.append([doctor_prov_val_ix, doctor_line])

            doctor_prov_val_ix = doctor_prov_val["bw_ix"]

        if not len(doctor_rc_lines):
            return False, f"unable to find any doctor for {doctor_name}"

        doc_pr_ix = []
        doc_line = []
        for ix, line in doctor_rc_lines:
            doc_pr_ix.append(ix)
            doc_line.append(line)

        scores = []
        for line_data in doc_line:
            similarity_score = self._doctor_similar_score(line_data)
            scores.append(similarity_score)

        max_idx = np.argmax(scores)
        doc_prov_ix, doc_prov_rc = doc_pr_ix[max_idx], doc_line[max_idx]
        logging.info(f"Doctor Found: {doc_prov_rc} ({max(scores)})")

        doc_prov_val = screen_details.loc[str(doc_prov_ix)]

        px = int((doc_prov_val["x"] + doc_prov_val["xx"]) / 2)
        py = int((doc_prov_val["y"] + doc_prov_val["yy"]) / 2)
        px += self.kr_coors[crop_type][0]
        py += self.kr_coors[crop_type][1]
        self.ui_agent.double_click_at(px, py)
        self.ui_agent.action(action="f11")

        logging.info(f"Found doctor from doctor's list using, {doctor_name}")
        return True, "found doctor"

    def _doctor_similar_score(self, line_data):
        f_name_sc = fuzz.partial_ratio(self.pr_data["Doctor-Details"]["First-Name"], line_data)
        l_name_sc = fuzz.partial_ratio(self.pr_data["Doctor-Details"]["Last-Name"], line_data)
        phone_sc = fuzz.partial_ratio(self.pr_data["Doctor-Details"]["Phone"], line_data)
        address_sc = fuzz.partial_ratio(self.pr_data["Doctor-Details"]["Address"], line_data)

        total_score = (f_name_sc + l_name_sc + phone_sc + address_sc) / 4
        logging.info(f"{line_data}, {total_score}")

        return total_score

    def _select_rx(self, rxs_details):

        self.ui_agent.action("f11")

        rx_name = rxs_details["Name"]
        rx_strength = re.sub(r'\D', '', rxs_details["Strength"])
        rx_search = f'{rx_name},{rx_strength}'

        self.ui_agent.ctrl_hotkey("d")
        self.ui_agent.ctrl_hotkey("a")
        self.ui_agent.action("backspace")

        self.ui_agent.write_text(text=rx_search)
        self.ui_agent.action("f5")
        self.ui_agent.sleep(2)

        drop_off_status, drop_off_message = self._analyze_drop_off(file_uploaded=True)
        if drop_off_status:
            logging.info(f"Found RX directly, {rx_search}")
            return True, ""

        rx_found, rx_message = self._found_rx_from_list()

        if rx_found:
            logging.info(f"Found RX from RX's list using, {rx_search}")
            self.ui_agent.action(action="f11")
            return True, rx_message

        self.ui_agent.ctrl_hotkey("a")
        self.ui_agent.action("enter")
        self.ui_agent.action("enter")
        self.ui_agent.sleep(1)
        self.ui_agent.alt_hotkey("g")

        gn_alt_status, gn_alt = self._alt_generic_list()
        if gn_alt_status:
            logging.info(f"Selected an alternative RX for, {rx_search}")
            return True, gn_alt

        return False, rx_message

    def _select_existed_rx(self, rxs_details):

        self.ui_agent.action("f3")
        crop_type = "right_half"
        search_for = "view"
        patient_page = self._check_kroll_page(crop_type, search_for)
        if not patient_page:
            return False, "Unable to load patient information"

        self.ui_agent.shift_hotkey("f3")
        self.ui_agent.sleep(1)

        self.ui_agent.alt_hotkey("o")
        self.ui_agent.action("f")

        rx_search = f'{rxs_details["Name"]}'
        self.ui_agent.write_text(text=rx_search)

        self.ui_agent.action("tab")
        self.ui_agent.action("tab")
        self.ui_agent.action("space")

        rx_existed, rx_message = self._found_rx_from_list()
        if rx_existed:
            self.ui_agent.action("y")
            return rx_existed, rx_message
        # else:
        #     self.ui_agent.alt_hotkey("o")
        #     self.ui_agent.action("f")

        rx_existed = False
        return rx_existed, rx_message

    def _found_rx_from_list(self):

        crop_type = "quad_1"
        search_for = "generic name"

        timeout = 5
        start_time = time.time()
        while True:
            self.ui_agent.sleep(1)
            screen_details, rx_generic_name_col, _ = self._find_in_screen(search_for, screen_section=crop_type)

            if rx_generic_name_col.empty:
                step_failure = True
            else:
                step_failure = False
                break

            time_threshold = time.time() - start_time
            if time_threshold > timeout:
                break

        if step_failure:

            crop_type = "upper_half"
            while True:
                self.ui_agent.sleep(1)
                screen_details, rx_generic_name_col, _ = self._find_in_screen(search_for, screen_section=crop_type)

                if rx_generic_name_col.empty:
                    step_failure = True
                else:
                    step_failure = False
                    break

                time_threshold = time.time() - start_time
                if time_threshold > timeout:
                    break

            if step_failure:
                return False, "genericname column not available"

        rx_generic_name_val_ix = rx_generic_name_col["bw_ix"]

        if rx_generic_name_val_ix == -1:
            return False, "no rx record found"

        rx_generic_name_val = screen_details.iloc[rx_generic_name_val_ix]

        vertical_diff = ((rx_generic_name_val["y"] - rx_generic_name_col["yy"]) /
                         (rx_generic_name_col["yy"] - rx_generic_name_col["y"]))
        logging.info(f"RX Vertical Difference: {vertical_diff}")

        if vertical_diff < 1:
            px = int((rx_generic_name_val["x"] + rx_generic_name_val["xx"]) / 2)
            py = int((rx_generic_name_val["y"] + rx_generic_name_val["yy"]) / 2)
            px += self.kr_coors[crop_type][0]
            py += self.kr_coors[crop_type][1]
            self.ui_agent.double_click_at(px, py)
            self.ui_agent.ss_portion(px-50, py-50, px+50, py+50)
            return True, "rx found"

        return False, "no rx record found"

    def _alt_generic_list(self):

        crop_type = "lower_half"
        search_for = "manufacturer"

        timeout = 5
        start_time = time.time()
        while True:
            self.ui_agent.sleep(1)
            screen_details, rx_manufacturer_col, _ = self._find_in_screen(search_for, screen_section=crop_type)

            if rx_manufacturer_col.empty:
                step_failure = True
            else:
                step_failure = False
                break

            time_threshold = time.time() - start_time
            if time_threshold > timeout:
                break

        if step_failure:
            return False, "'manufacturer' column not available in generic alternative"

        rx_manu_val_ix = rx_manufacturer_col["bw_ix"]
        rx_rc_lines = []
        while True:

            if rx_manu_val_ix == -1:
                break

            rx_manu_val = screen_details.iloc[rx_manu_val_ix]
            right_word_ix = rx_manu_val["sd_ix"]

            line_words = []
            while True:
                if right_word_ix == -1:
                    break

                right_word = screen_details.iloc[right_word_ix]
                line_words.append(right_word)

                right_word_ix = right_word["sd_ix"]

            line_words = line_words[::-1]
            rx_rc_lines.append(line_words)

            rx_manu_val_ix = rx_manu_val["bw_ix"]

        if not len(rx_rc_lines):
            return False, f"unable to find any alternative generic"

        on_hand_line_rc = []
        for line in rx_rc_lines:
            if not len(line):
                break

            on_hand = 0
            for word in line:
                try:
                    on_hand = int(word["txt"])
                    break
                except (ValueError, TypeError):
                    continue

            line_x, line_y = int((line[0]["x"] + line[0]["xx"])/2), int((line[0]["y"] + line[0]["yy"])/2)
            on_hand_line_rc.append([on_hand, (line_x, line_y)])

        if not len(on_hand_line_rc):
            return False, f"unable to find any alternative generic"

        max_sublist = max(on_hand_line_rc, key=lambda x: x[0])
        if max_sublist[0] != 0:
            px, py = max_sublist[1]
            px += self.kr_coors[crop_type][0]
            py += self.kr_coors[crop_type][1]
            self.ui_agent.click_at(px, py)

        self.ui_agent.action("enter")
        self.ui_agent.action("enter")
        return True, ""

    def _rx_pack_size(self):
        self.ui_agent.action(action="f5")

        crop_type = "quad_3"
        search_for = "pack size"

        timeout = 5
        start_time = time.time()
        while True:
            self.ui_agent.sleep(1)
            screen_details, pack_size_pos, _ = self._find_in_screen(search_for, screen_section=crop_type)

            if pack_size_pos.empty:
                step_failure = True
            else:
                step_failure = False
                break

            time_threshold = time.time() - start_time
            if time_threshold > timeout:
                break

        if step_failure:
            return False, "unable to find RX pack size"

        try:
            pack_size = screen_details.iloc[pack_size_pos["sd_ix"]]["txt"]
            pack_size = float(pack_size)

            return pack_size, "Found Pack Size"
        except Exception as e:
            logging.error(f"Pack Size: {e}")
            return False, "unable to find RX pack size"

    def _rx_usage_update(self, rxs_details, pack_size, clear_field=False):

        if rxs_details["Disp_In_Pack_Size"] and pack_size:
            new_disp_qty = float(rxs_details["Quantity"])/float(pack_size)
            if new_disp_qty % 1 == 0:
                new_disp_qty = max(1, int(new_disp_qty))
            else:
                new_disp_qty = int(float(new_disp_qty)) + 1

            logging.info("Old Disp QTY: {rxs_details['Quantity']}")
            rxs_details["Quantity"] = format(new_disp_qty * float(pack_size), ".2f")

        # Display a message box to confirm about DISP_QTY
        # if rxs_details["Special_Case"]:
        # change_disp_qty = self.ui_agent.alter_disp_qty(rxs_details['Name'], rxs_details["Quantity"])
        # if change_disp_qty == "Change":
        #     disp_qty = self.ui_agent.new_disp_qty(rxs_details['Name'])
        #     if disp_qty is not None:
        #         rxs_details["Quantity"] = disp_qty

        self.ui_agent.ctrl_hotkey("d")

        sig = "1T" if not len(rxs_details["Sig-Instruction"]) else rxs_details["Sig-Instruction"]
        if self.patient_age <= 14:
            sig = sig.replace("TAKE", "GIVE")
        logging.info(f"SIG: {sig}")
        self.ui_agent.action("tab")
        if clear_field:
            self.ui_agent.ctrl_hotkey("a")
            self.ui_agent.action("backspace")
        self.ui_agent.write_text(text=sig)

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

        self.ui_agent.action("tab")
        if clear_field:
            self.ui_agent.ctrl_hotkey("a")
            self.ui_agent.action("backspace")
        self.ui_agent.write_text(text=qty)

        self.ui_agent.action("tab")
        if clear_field:
            self.ui_agent.ctrl_hotkey("a")
            self.ui_agent.action("backspace")
        self.ui_agent.write_text(text=refills)

        self.ui_agent.action("tab")
        if clear_field:
            self.ui_agent.ctrl_hotkey("a")
            self.ui_agent.action("backspace")
        self.ui_agent.write_text(text=days)

        if self.patient_nursing:
            crop_type = "quad_4"
            search_for = "date"

            screen_details, date_pos_rc, date_pos_pos = self._find_in_screen(search_for, screen_section=crop_type)

            if not date_pos_rc.empty:
                w, h = int(date_pos_rc["xx"] - date_pos_rc["x"]), int(date_pos_rc["yy"] - date_pos_rc["y"])
                px, py = date_pos_pos

                px += int(w/1.5)
                py -= int(h*3)

                self.ui_agent.click_at(px, py)
                self.ui_agent.ctrl_hotkey("a")
                self.ui_agent.action("backspace")
                self.ui_agent.write_text(text=auth_qty)

    def _check_kroll_page(self, crop_type, search_for, timeout=10):

        start_time = time.time()
        patient_page = False
        while True:
            self.ui_agent.sleep(1)
            screen_details, view_found, _ = self._find_in_screen(search_for, screen_section=crop_type)
            if not view_found.empty:
                patient_page = True
                break

            time_threshold = time.time() - start_time
            if time_threshold > timeout:
                break

        return patient_page

    def _on_drop_off_page(self, timeout=5, file_uploaded=False):

        start_time = time.time()
        while True:
            self.ui_agent.action(action="f11")
            self.ui_agent.sleep(1)
            drop_off_status, drop_off_message = self._analyze_drop_off(file_uploaded)
            if drop_off_status:
                on_drop_off_screen = True
                break
            else:
                on_drop_off_screen = False

            time_threshold = time.time() - start_time
            if time_threshold > timeout:
                break

        return on_drop_off_screen, "something went wrong - not on correct screen - drop off"

    def _find_in_screen(self, search_for, screen_section="full", screen_data=pd.DataFrame(), window_type="kroll"):
        if screen_data.empty:
            if window_type == "full":
                window = self.ui_agent.full_screenshot()
            else:
                window = self.ui_agent.ss_kroll_window()

            screen_data = get_ocr(window, section=screen_section)
            # screen_data.to_excel(f"temp_{search_for}.xlsx")

        positions = screen_data[
            screen_data['txt'].str.contains(f'\\b{search_for}\\b', case=False, regex=True)
        ].index.to_list()

        pos_rc = pd.Series()
        word_pos = False

        if not len(positions):
            return screen_data, pos_rc, word_pos

        pos_rc = screen_data.loc[positions[0]]
        px = int((pos_rc["x"] + pos_rc["xx"]) / 2)
        py = int((pos_rc["y"] + pos_rc["yy"]) / 2)
        px += self.kr_coors[screen_section][0]
        py += self.kr_coors[screen_section][1]

        word_pos = (px, py)

        return screen_data, pos_rc, word_pos

    def _upload_pres_file(self):

        # S6: get upload script button and upload file
        drop_off_status, drop_off_message = self._analyze_drop_off()
        if not drop_off_status:
            return self.error_return(drop_off_message)
        logging.info(f"Found upload script button via {drop_off_message} @ {self.script_image_pos}")

        # S6: upload prescription document
        script_x, script_y = self.script_image_pos
        self.ui_agent.click_at(script_x, script_y)

        timeout = 30
        start_time = time.time()
        process_success = True
        while True:
            self.ui_agent.sleep(2)
            crop_type = "lower_half"
            search_for = "cancel"
            _, cancel_rc, cancel_pos = self._find_in_screen(search_for, screen_section=crop_type)

            search_for = "o k"
            _, ok_rc, ok_pos = self._find_in_screen(search_for, screen_section=crop_type)

            if cancel_rc.empty and ok_rc.empty:
                break

            if not cancel_rc.empty:
                px, py = cancel_pos
                self.ui_agent.click_at(px, py)

            if not ok_rc.empty:
                px, py = ok_pos
                self.ui_agent.click_at(px, py)

            time_threshold = time.time() - start_time
            if time_threshold > timeout:
                process_success = False
                break

        if process_success:
            self.ui_agent.sleep(1)
            self.ui_agent.ctrl_hotkey("l")
            self.ui_agent.sleep(1)
            self.ui_agent.action("o")

            self.ui_agent.sleep(2)
            self.ui_agent.write_text(text=self.pres_path, action="enter")
            self.ui_agent.sleep(5)
            self.ui_agent.ctrl_hotkey("s")
            self.ui_agent.sleep(2)
        else:
            return False

        return True

    @staticmethod
    def _collect_prescription_data(prescription_path):
        if os.path.exists(prescription_path):
            with open(prescription_path, 'r') as json_file:
                data = json.load(json_file)
                logging.info(f"Prescription data loaded successfully from, {prescription_path}")
                return data
        else:
            return False
