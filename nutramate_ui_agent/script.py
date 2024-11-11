import os
import re
import io
import json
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
    except Exception as e:
        return pd.DataFrame()


class ProcessPrescription:

    def __init__(self, prescription_path, prescription_data_path, ui_agent_obj):
        self.pr_data = self._collect_prescription_data(prescription_data_path)
        if not self.pr_data:
            logging.info(f"Unable to load Prescription data!")
            exit()

        self.ui_agent = ui_agent_obj

        self.pres_path = prescription_path
        self.script_image_pos = None

        self.patient_nursing = False
        self.kr_x, self.kr_y = 0, 0
        self.kr_coors = {}
        self.doctor_name = False

    def error_return(self, message):
        self.ui_agent.alt_hotkey("tab")
        return {
            "error": message
        }

    def success_return(self, message):
        self.ui_agent.alt_hotkey("tab")
        return {
            "success": message
        }

    def _get_kroll_coordinates(self, telus_screen_details):

        telus_window_pos = telus_screen_details[
            telus_screen_details['txt'].str.contains(f'\\b{"start screen"}\\b', case=False, regex=True)
        ].index.to_list()
        telus_window_pos = telus_window_pos[0]
        telus_window_pos = telus_screen_details.loc[str(telus_window_pos)]
        kr_x, kr_y = telus_window_pos["x"], telus_window_pos["y"]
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

        logging.info(f"Kroll Window Pos: {((kr_x, kr_y), (kr_xx, kr_yy))}")
        logging.info(f"Kroll Window Parts: {self.kr_coors}")

    def _analyze_drop_off(self):

        crop_type = "left_half"

        # get import script image pos
        screen_details = get_ocr(self.ui_agent.ss_kroll_window(), section=crop_type)
        import_button_pos = screen_details[
            screen_details['txt'].str.contains(f'\\b{"import script image"}\\b', case=False, regex=True)
        ].index.to_list()
        if len(import_button_pos):
            return_message = "import"
        else:
            import_button_pos = screen_details[
                screen_details['txt'].str.contains(f'\\b{"scan script"}\\b', case=False, regex=True)
            ].index.to_list()

            if len(import_button_pos):
                return_message = "scan"
            else:
                return False, "unable to find button 'import script image'"

        import_button_rc = screen_details.loc[import_button_pos[0]]
        px = int((import_button_rc["x"] + import_button_rc["xx"]) / 2)
        py = int((import_button_rc["y"] + import_button_rc["yy"]) / 2)
        px += self.kr_coors[crop_type][0]
        py += self.kr_coors[crop_type][1]
        self.script_image_pos = (px, py)

        return True, return_message

    def execute(self):

        try:
            # S1: open software
            self.ui_agent.alt_hotkey("tab")

            # S2: open drop-off window and check if correct window
            self.ui_agent.alt_hotkey("x")
            self.ui_agent.sleep(1)
            screen_details = get_ocr(self.ui_agent.full_screenshot(), section="quad_1")
            telus_window = (screen_details['txt'].str.
                            contains(f'\\b{"start screen"}\\b', case=False, regex=True).any())
            if not telus_window:
                return self.error_return("not able to find correct window - TELUS")

            # S2.1: Get Kroll Window Screen
            self._get_kroll_coordinates(screen_details)

            # S3: search and select patient
            patient_found, patient_message = self._select_patient()
            if not patient_found:
                return self.error_return(patient_message)

            self.ui_agent.sleep(1)
            # S3.1: check if any pop up window
            for _ in range(0, 3):
                crop_type = "lower_half"
                screen_details = get_ocr(self.ui_agent.ss_kroll_window(), section=crop_type)
                ok_button_pos = screen_details[
                    screen_details['txt'].str.contains(f'\\b{"o k"}\\b', case=False, regex=True)
                ].index.to_list()

                if not len(ok_button_pos):
                    break

                ok_button_pos = ok_button_pos[-1]
                ok_button_data = screen_details.loc[str(ok_button_pos)]

                px = int((ok_button_data["x"] + ok_button_data["xx"]) / 2)
                py = int((ok_button_data["y"] + ok_button_data["yy"]) / 2)
                px += self.kr_coors[crop_type][0]
                py += self.kr_coors[crop_type][1]

                self.ui_agent.click_at(px, py)

            # S3.2: check if patient is in nursing or not
            crop_type = "quad_3"
            screen_details = get_ocr(self.ui_agent.ss_kroll_window(), section=crop_type)
            nursing_ward_pos = screen_details[
                screen_details['txt'].str.contains(f'\\b{"ward"}\\b', case=False, regex=True)
            ].index.to_list()
            if len(nursing_ward_pos):
                self.patient_nursing = True
            logging.info(f"Patient is in Nursing Home: {self.patient_nursing}")

            # S3.3: move to drop off and check if on correct screen
            self.ui_agent.action(action="f11")
            self.ui_agent.sleep(1)
            crop_type = "quad_1"

            screen_details = get_ocr(self.ui_agent.ss_kroll_window(), section=crop_type)
            drop_off_window = (screen_details['txt'].str.
                               contains(f'\\b{"rx dropoff form"}\\b', case=False, regex=True).any())
            if not drop_off_window:
                return self.error_return("something went wrong - not on correct screen - drop off")

            # S4: search and select doctor
            doctor_found, doctor_message = self._select_doctor()
            if not doctor_found:
                return self.error_return(doctor_message)

            # S5: fill prescription details:
            for rxs_details in self.pr_data["Medicine-Details"]:

                if not len(rxs_details["Name"]):
                    continue

                rx_existed, rx_message = self._select_existed_rx(rxs_details)
                if "genericname" in rx_message:
                    return self.error_return(rx_message)

                logging.info(f'RX {rxs_details["Name"]} Exists: {rx_existed}')

                if rx_existed:
                    self._select_doctor()
                    self.ui_agent.sleep(0.5)
                    self._rx_usage_update(rxs_details, clear_field=True)
                else:
                    logging.info(f'Searching Fresh RX')
                    rxs_fill_status, rx_message = self._select_rx(rxs_details)
                    if not rxs_fill_status:
                        return self.error_return(rx_message)
                    self.ui_agent.sleep(0.5)
                    self._rx_usage_update(rxs_details)

                self.ui_agent.ctrl_hotkey("s")

            # S6: get upload script button and upload file
            drop_off_status, drop_off_message = self._analyze_drop_off()
            if not drop_off_status:
                return self.error_return(drop_off_message)

            # S5: upload prescription document
            script_x, script_y = self.script_image_pos
            self.ui_agent.click_at(script_x, script_y)

            self.ui_agent.sleep(0.5)
            if "scan" in drop_off_message:

                self.ui_agent.sleep(2)
                crop_type = "quad_4"

                screen_details = get_ocr(self.ui_agent.ss_kroll_window(), section=crop_type)
                import_button_pos = screen_details[
                    screen_details['txt'].str.contains(f'\\b{"cancel"}\\b', case=False, regex=True)
                ].index.to_list()
                if len(import_button_pos):
                    import_button_rc = screen_details.loc[import_button_pos[0]]
                    px = int((import_button_rc["x"] + import_button_rc["xx"]) / 2)
                    py = int((import_button_rc["y"] + import_button_rc["yy"]) / 2)
                    px += self.kr_coors[crop_type][0]
                    py += self.kr_coors[crop_type][1]
                    self.script_image_pos = (px, py)
                    self.ui_agent.click_at(px, py)

                crop_type = "lower_half"
                self.ui_agent.sleep(2)
                screen_details = get_ocr(self.ui_agent.ss_kroll_window(), section=crop_type)
                import_button_pos = screen_details[
                    screen_details['txt'].str.contains(f'\\b{"o k"}\\b', case=False, regex=True)
                ].index.to_list()
                if len(import_button_pos):
                    import_button_rc = screen_details.loc[import_button_pos[0]]
                    px = int((import_button_rc["x"] + import_button_rc["xx"]) / 2)
                    py = int((import_button_rc["y"] + import_button_rc["yy"]) / 2)
                    px += self.kr_coors[crop_type][0]
                    py += self.kr_coors[crop_type][1]
                    self.script_image_pos = (px, py)
                    self.ui_agent.click_at(px, py)

                self.ui_agent.sleep(2)
                self.ui_agent.ctrl_hotkey("l")
                self.ui_agent.sleep(2)
                self.ui_agent.action("o")

            self.ui_agent.sleep(1)
            self.ui_agent.write_text(text=self.pres_path, action="enter")
            self.ui_agent.sleep(1)
            self.ui_agent.ctrl_hotkey("s")
            self.ui_agent.sleep(2)

            # S7: click on fill-now
            # self.ui_agent.ctrl_hotkey("f")

            return self.success_return("process completed!")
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

        crop_type = "upper_half"
        screen_details = get_ocr(self.ui_agent.ss_kroll_window(), section=crop_type)
        patient_dob_col = screen_details[
            screen_details['txt'].str.contains(f'\\b{"last name"}\\b', case=False, regex=True)
        ].index.to_list()

        patient_dob_col = patient_dob_col[0]
        patient_dob_col = screen_details.loc[str(patient_dob_col)]
        patient_dob_ix = patient_dob_col["bw_ix"]

        if patient_dob_ix != -1:
            patient_val = screen_details.iloc[patient_dob_ix]

            vertical_diff = ((patient_val["y"] - patient_dob_col["yy"]) /
                             (patient_dob_col["yy"] - patient_dob_col["y"]))
            logging.info(f"Patient Vertical Difference: {vertical_diff}")
            if vertical_diff < 1:
                self.ui_agent.action(action="1")
                self.ui_agent.action(action="enter")
                self.ui_agent.action(action="f11")

                return True, "found patient"

        patient_col = screen_details[
            screen_details['txt'].str.contains(f'\\b{"last"}\\b', case=False, regex=True)
        ].index.to_list()
        patient_search_col = patient_col[0]
        patient_search_col = screen_details.loc[str(patient_search_col)]
        y, xx, yy = patient_search_col["y"], patient_search_col["xx"], patient_search_col["yy"]
        half_h = int((yy - y)/2)
        px, py = xx, int(yy + half_h)
        px += self.kr_coors[crop_type][0]
        py += self.kr_coors[crop_type][1]
        self.ui_agent.double_click_at(px, py)

        # search patient using name and dob
        patient_name = self.pr_data["Patient-Details"]["Last-Name"]
        patient_dob = self.pr_data["Patient-Details"]["DOB"]

        if not len(patient_name) and not len(patient_dob):
            return False, "patient name and dob, not available"

        self.ui_agent.write_text(text=patient_name, action="enter")

        screen_details = get_ocr(self.ui_agent.ss_kroll_window(), section=crop_type)
        patient_dob_col = screen_details[
            screen_details['txt'].str.contains(f'\\b{"birth"}\\b', case=False, regex=True)
        ].index.to_list()

        if not len(patient_dob_col):
            return False, "unable to find birth column in search list"

        patient_dob_col = patient_dob_col[0]
        patient_dob_ix = screen_details.loc[patient_dob_col, "bw_ix"]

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

        crop_type = "upper_half"

        # search doctor from list of doctors
        screen_details = get_ocr(self.ui_agent.ss_kroll_window(), section=crop_type)
        doctor_prov_col = screen_details[
            screen_details['txt'].str.contains(f'\\b{"prov"}\\b', case=False, regex=True)
        ].index.to_list()
        if not len(doctor_prov_col):
            return True, "found doctor with single click"

        doctor_prov_ix = doctor_prov_col[0]
        doctor_prov_val_ix = screen_details.loc[str(doctor_prov_ix), "bw_ix"]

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

        # rxs_name = rxs_details["Name"]
        rx_name = rxs_details["Name"]
        rx_strength = re.sub(r'\D', '', rxs_details["Strength"])

        rx_search = f'{rx_name},{rx_strength}'
        self.ui_agent.ctrl_hotkey("d")
        self.ui_agent.write_text(text=rx_search)
        self.ui_agent.action("f5")

        rx_found, rx_message = self._found_rx_from_list()

        if not rx_found and "genericname" not in rx_message:
            return False, rx_message

        # self.ui_agent.action(action="1")
        # self.ui_agent.action(action="enter")
        self.ui_agent.action(action="f11")

        return True, rx_message

    def _select_existed_rx(self, rxs_details):

        self.ui_agent.action("f3")
        self.ui_agent.shift_hotkey("f3")
        self.ui_agent.alt_hotkey("o")
        self.ui_agent.action("f")

        rx_name = rxs_details["Name"]
        rx_strength = re.sub(r'\D', '', rxs_details["Strength"])

        rx_search = f'{rx_name}'
        self.ui_agent.write_text(text=rx_search)

        self.ui_agent.action("tab")
        self.ui_agent.action("tab")
        self.ui_agent.action("space")

        rx_existed, rx_message = self._found_rx_from_list()
        if rx_existed:
            self.ui_agent.action("y")

        return rx_existed, rx_message

    def _found_rx_from_list(self):

        crop_type = "upper_half"

        screen_details = get_ocr(self.ui_agent.ss_kroll_window(), section=crop_type)
        rx_generic_name_col = screen_details[
            screen_details['txt'].str.contains(f'\\b{"generic name"}\\b', case=False, regex=True)
        ].index.to_list()

        if not len(rx_generic_name_col):
            return False, "genericname column not available"

        rx_generic_name_ix = rx_generic_name_col[0]
        rx_generic_name_col = screen_details.loc[str(rx_generic_name_ix)]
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
            return True, "rx found"

        return False, "no rx record found"

    def _rx_usage_update(self, rxs_details, clear_field=False):

        self.ui_agent.ctrl_hotkey("d")

        sig = "1T" if not len(rxs_details["Sig-Instruction"]) else rxs_details["Sig-Instruction"]
        self.ui_agent.action("tab")
        if clear_field:
            self.ui_agent.ctrl_hotkey("a")
            self.ui_agent.action("backspace")
        self.ui_agent.write_text(text=sig)

        if self.patient_nursing:
            qty = "28"
            refills = "0"
            days = "0"
        else:
            qty = "1" if not len(rxs_details["Quantity"]) else rxs_details["Quantity"]
            refills = "1" if not len(rxs_details["Refills"]) else rxs_details["Refills"]
            days = "1" if not len(rxs_details["Days"]) else rxs_details["Days"]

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

    @staticmethod
    def _collect_prescription_data(prescription_path):
        if os.path.exists(prescription_path):
            with open(prescription_path, 'r') as json_file:
                data = json.load(json_file)
                logging.info(f"Prescription data loaded successfully from, {prescription_path}")
                return data
        else:
            return False
