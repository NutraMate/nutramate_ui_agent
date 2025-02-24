import os
import yaml
import copy
import json
import base64
import logging
import requests
from concurrent.futures import ProcessPoolExecutor

import streamlit as st

from datetime import datetime
from dotenv import load_dotenv

from modules import ProcessPrescription


DOC_EXT_URL = os.getenv('RXS_EXTRACTOR_URL')
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_FLOW_CONFIG = os.path.join(BASE_DIR, "nutramate_ui_agent", "configs", "patient_prescription_uploader_flow.yml")

logging.basicConfig(
    filename=os.path.join(BASE_DIR, 'ui_agent.log'),
    format="{asctime} - {levelname} - [{module}.{funcName}] - {message}",
    style="{",
    datefmt="%Y-%m-%d %H:%M",
    level=logging.DEBUG,
)

load_dotenv()

# Define the folders for saving files
STORAGE_FOLDER = os.path.join(BASE_DIR, "storage")


# Function to save JSON data locally
def save_json_data(data, json_file_path, pdf_loc=""):

    if "PDF" in data.keys():
        pdf_base64 = data.get("PDF", "").strip()
        if len(pdf_base64):
            pdf_data = base64.b64decode(pdf_base64)

            with open(pdf_loc, 'wb') as pdf_file:
                pdf_file.write(pdf_data)

        data.pop("PDF", None)

    with open(json_file_path, "w") as fd:
        json.dump(data, fd, indent=4)


def load_pres_data(file_path):
    if os.path.exists(file_path):
        with open(file_path, 'r') as json_f:
            return json.load(json_f)
    else:
        return {
            "Doctor-Details": {
                "Title": "",
                "First-Name": "",
                "Last-Name": "",
                "Suffix": "",
                "Phone": "",
                "Fax": "",
                "Address": ""
            },
            "Patient-Details": {
                "First-Name": "",
                "Last-Name": "",
                "Phone": "",
                "Gender": "",
                "DOB": "",
                "PHN": "",
                "Address": ""
            },
            "Medicine-Details": [
                {
                    "SubstitutionAllowed": "",
                    "Name": "",
                    "GenericName": "",
                    "DBBrandName": "",
                    "Strength": "",
                    "Form": "",
                    "Special_Case": "",
                    "Additional_Action": "",
                    "Sig-Instruction": "",
                    "Quantity": 0,
                    "Refills": 0,
                    "Days": "",
                    "Route": "",
                    "Start-Date": "",
                    "End-Date": "",
                }
            ],
        }


def check_server_status():
    response = requests.get(DOC_EXT_URL)
    if response.status_code == 200:
        return True
    else:
        return False


def process_prescription_on_server(file_path):

    with open(file_path, 'rb') as file:
        files = {'prescription_file': file}
        response = requests.post(DOC_EXT_URL, files=files)

    logging.info(f"Doc Extractor Status Code: {response.status_code}")

    if response.status_code != 201:
        logging.info(f"UI Analysis API Error: {response.json()}")
        return {}

    return response.json()


def process_automation(img_path, prs_path, fc_path, lg_path, start_over_ask=False):

    try:
        sample_config_path = copy.copy(fc_path)
        # Execute the ProcessPrescription task
        if not os.path.exists(fc_path) or start_over_ask:
            fc_path = DEFAULT_FLOW_CONFIG

        process_rs, updated_flow_config = ProcessPrescription(img_path, prs_path, fc_path, lg_path).execute()

        with open(sample_config_path, "w") as yml_file:
            yaml.dump(updated_flow_config, yml_file)
        print(f"Configuration updated and saved @ {sample_config_path}")

        return process_rs
    except Exception as err:
        return {"error": str(err)}


if __name__ == '__main__':

    # Streamlit app
    st.set_page_config(page_title="NutraMateAI", page_icon="🤖", layout="wide")

    st.markdown(
        """
        <script>
        document.addEventListener('keydown', function(event) {
            if (event.key === 'Enter' && event.target.nodeName !== 'TEXTAREA') {
                event.preventDefault();
            }
        });
        </script>
        <style>
        button {
            float: right;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

    sample_name, up_file_path, pres_path, ext_path, pdf_path = ["" for _ in range(0, 5)]

    windows_sec = st.columns([2, 3])
    with windows_sec[1]:
        st.title("NutraMateAI")

        # Upload Section
        uploaded_file = st.file_uploader("Upload Prescription",
                                         type=["pdf", "tiff", "tif", "png", "jpg", "jpeg"])

        if uploaded_file is not None:

            # Display the image on the left
            sample_name, ext = uploaded_file.name.split(".")
            storage_path = os.path.join(BASE_DIR, "storage", sample_name)
            os.makedirs(storage_path, exist_ok=True)
            storage_path = str(storage_path)

            up_file_path = os.path.join(storage_path, f"uploaded_file.{ext}")
            with open(up_file_path, "wb") as up_f:
                up_f.write(uploaded_file.getbuffer())

            pres_path = os.path.join(storage_path, "prescription.json")
            ext_path = os.path.join(storage_path, "extraction.json")
            pdf_path = os.path.join(storage_path, "sample.pdf")
            config_path = os.path.join(storage_path, "automation_flow_config.yml")
            logs_path = os.path.join(storage_path, "logs.log")

            if os.path.exists(pres_path):
                os.remove(pres_path)

            if check_server_status():
                upload_to_server = st.button("Upload Prescription for Extraction")
                if upload_to_server:
                    with st.spinner(f"Processing Prescription..."):
                        pres_data = process_prescription_on_server(up_file_path)

                    if len(list(pres_data.keys())):
                        save_json_data(pres_data, ext_path, pdf_path)
                        st.success(f"Prescription Data saved to {ext_path}")
                    else:
                        st.error(f"Unable to process, some error occurred!")

                    if "Image2TextScore" in pres_data.keys():
                        if pres_data["Image2TextScore"] < 80:
                            st.error(f"Sorry, prescription image quality not enough to process it further.\n"
                                     f"Image to Text Score is less then 80% "
                                     f"({format(pres_data["Image2TextScore"], '.2f')}%)")
                            st.stop()

            else:
                st.button("Upload Prescription for Extraction", disabled=True)

            pres_json_data = load_pres_data(ext_path)

            st.divider()

    with windows_sec[0]:
        if os.path.exists(pdf_path):
            # Read the PDF file and encode it in base64 for embedding
            with open(pdf_path, "rb") as f:
                base64_pdf = base64.b64encode(f.read()).decode("utf-8")

            # Embed PDF in an iframe
            pdf_display = (f'<iframe src="data:application/pdf;base64,{base64_pdf}" '
                           f'style="position:fixed;top:50px" width="33%" height="85%" type="application/pdf"></iframe>')
            st.markdown(pdf_display, unsafe_allow_html=True)

    with windows_sec[1]:

        if uploaded_file is not None:

            st.markdown("Doctor's Details")

            if pres_json_data["Doctor-Details"]:
                v_title = pres_json_data["Doctor-Details"]["Title"]
                v_f_name = pres_json_data["Doctor-Details"]["First-Name"]
                v_l_name = pres_json_data["Doctor-Details"]["Last-Name"]
                v_suffix = pres_json_data["Doctor-Details"]["Suffix"]
                v_phone = pres_json_data["Doctor-Details"]["Phone"]
                v_fax = pres_json_data["Doctor-Details"]["Fax"]
                v_address = pres_json_data["Doctor-Details"]["Address"]
            else:
                v_title, v_f_name, v_l_name, v_suffix, v_phone, v_fax, v_address = ["" for _ in range(0, 7)]

            d_cols = st.columns([1, 2, 2, 2])
            d_title = d_cols[0].text_input("TITLE", key="D-TITLE", value=v_title)
            d_f_name = d_cols[1].text_input("FIRST NAME", key="D-FIRST-NAME", value=v_f_name)
            d_l_name = d_cols[2].text_input("LAST-NAME", key="D-LAST-NAME", value=v_l_name)
            d_phone = d_cols[3].text_input("PHONE", key="D-PHONE", value=v_phone)

            with st.expander("Additional Doctor Details"):
                d_cols = st.columns([1, 1])
                d_suffix = d_cols[0].text_input("Suffix", key="D-SUFFIX", value=v_suffix)
                d_fax = d_cols[1].text_input("FAX", key="D-FAX", value=v_fax)

                d_address = st.text_area("ADDRESS", key="D-ADDRESS", value=v_fax)

            st.divider()

            st.markdown("Patient's Details")

            if pres_json_data["Patient-Details"]:
                v_f_name = pres_json_data["Patient-Details"]["First-Name"]
                v_l_name = pres_json_data["Patient-Details"]["Last-Name"]
                v_gender = pres_json_data["Patient-Details"]["Gender"]
                v_phone = pres_json_data["Patient-Details"]["Phone"]
                v_dob = pres_json_data["Patient-Details"]["DOB"]
                v_dob = datetime.strptime(v_dob, '%d-%b-%Y') if v_dob else False
                v_phn = pres_json_data["Patient-Details"]["PHN"]
                v_address = pres_json_data["Patient-Details"]["Address"]
            else:
                v_f_name, v_l_name, v_gender, v_phone, v_phn, v_address = ["" for _ in range(0, 6)]
                v_dob = False

            p_cols = st.columns([1, 1, 1])
            p_f_name = p_cols[0].text_input("FIRST-NAME", key="P-FIRST-NAME", value=v_f_name)
            p_l_name = p_cols[1].text_input("LAST-NAME", key="P-LAST-NAME", value=v_l_name)
            p_phn = p_cols[2].text_input("PHN", key="P-PHN", value=v_phn)

            with st.expander("Additional Patient Details"):
                p_cols = st.columns([1, 1, 1])
                p_phone = p_cols[0].text_input("PHONE", key="P-PHONE", value=v_phone)
                if v_dob:
                    p_dob = p_cols[1].date_input("DOB", key="P-DOB", value=v_dob)
                else:
                    p_dob = p_cols[1].date_input("DOB", key="P-DOB")
                p_gender = p_cols[2].text_input("GENDER", key="P-GENDER", value=v_gender)

                p_address = st.text_area("ADDRESS", key="P-ADDRESS", value=v_address)

            st.divider()

            st.markdown("Medicines Details")

            med_count = len(pres_json_data["Medicine-Details"]) if pres_json_data["Medicine-Details"] else 1
            num_medicines = st.number_input("How many medicines?", min_value=1, max_value=20, step=1, value=med_count)

            medicines_data = []
            for i in range(int(num_medicines)):
                st.write(f"Medicine {i + 1}")

                mr_total_qty = 0
                if pres_json_data["Medicine-Details"] and i < len(pres_json_data["Medicine-Details"]):

                    m_sub = pres_json_data["Medicine-Details"][i]["SubstitutionAllowed"]
                    mr_name = pres_json_data["Medicine-Details"][i]["GenericName"]
                    if (not m_sub) or (not len(mr_name)):
                        mr_name = pres_json_data["Medicine-Details"][i]["Name"]

                    mr_stg = pres_json_data["Medicine-Details"][i]["Strength"]
                    mr_form = pres_json_data["Medicine-Details"][i]["Form"]
                    mr_sig = pres_json_data["Medicine-Details"][i]["Sig-Instruction"]
                    mr_qty = pres_json_data["Medicine-Details"][i]["Quantity"]
                    mr_refills = pres_json_data["Medicine-Details"][i]["Refills"]
                    mr_days = pres_json_data["Medicine-Details"][i]["Days"]
                    mr_route = pres_json_data["Medicine-Details"][i]["Route"]

                    mr_qty = int(mr_qty)
                    mr_refills = int(mr_refills)

                    mr_total_qty = int(mr_qty) * (int(mr_refills) + 1)

                    mr_special_case = pres_json_data["Medicine-Details"][i]["Special_Case"]
                    mr_additional_step = pres_json_data["Medicine-Details"][i]["Additional_Action"]
                    if mr_special_case:
                        st.warning(f"** Rx is in Special Case, please check the Disp Qty ({mr_additional_step}).")
                else:
                    mr_name, mr_stg, mr_form, mr_sig, mr_days, mr_route = ["" for _ in range(0, 6)]
                    mr_qty, mr_refills, mr_total_qty = [0 for _ in range(0, 3)]
                    mr_special_case = False
                    mr_additional_step = ""
                    m_sub = False

                m_cols = st.columns([1, 1, 1])

                m_name = m_cols[0].text_input("NAME", key="M-NAME-"+str(i), value=mr_name)
                # m_sub_allowed = m_cols[0].checkbox("SUBSTITUTION ALLOWED",
                # key="S-ALLOW-" + str(i), value=m_sub, disabled=True)
                m_in_pack_size = m_cols[0].checkbox("DISP (IN PACK SIZE)",  key="P-SIZE-"+str(i), value=mr_special_case)
                m_stg = m_cols[1].text_input("STRENGTH", key="M-STRENGTH-"+str(i), value=mr_stg)
                m_form = m_cols[2].text_input("FORM", key="M-FORM-"+str(i), value=mr_form)

                m_sig = st.text_input("SIG-INSTRUCTION", key="M-SIG"+str(i), value=mr_sig)

                m_cols = st.columns([3, 1, 3, 1, 3])
                m_quantity = m_cols[0].text_input("DISP QTY", key="M-QUANTITY"+str(i), value=mr_qty)
                with m_cols[1]:
                    st.markdown("<div style='text-align: center; font-size: 18px;'>+</div>", unsafe_allow_html=True)
                m_refills = m_cols[2].text_input("REFILLS", key="P-REFILLS"+str(i), value=mr_refills)
                with m_cols[3]:
                    st.markdown("<div style='text-align: center; font-size: 18px;'>=</div>", unsafe_allow_html=True)

                mr_total_qty = int(m_quantity) * (int(m_refills) + 1)
                total = m_cols[4].text_input("AUTH QTY", key="P-AUTH_QTY" + str(i), value=mr_total_qty)

                m_cols = st.columns([3, 1, 3, 1, 3])
                m_days = m_cols[0].text_input("DAYS", key="P-DAYS"+str(i), value=mr_days)
                m_route = m_cols[2].text_input("ROUTE", key="P-ROUTE"+str(i), value=mr_route)

                medicines_data.append({
                    "Name": m_name,
                    "Strength": m_stg,
                    "Form": m_form,
                    "Sig-Instruction": m_sig,
                    "Quantity": m_quantity,
                    "Refills": m_refills,
                    "Days": m_days,
                    "Route": m_route,
                    "Special_Case": mr_special_case,
                    "Additional_Action": mr_additional_step,
                    "Disp_In_Pack_Size": m_in_pack_size
                })

                st.markdown(
                    "<h4 style='text-align: center;'>********</h4>",
                    unsafe_allow_html=True
                )

            st.divider()

            t_cols = st.columns([1, 1, 1])
            date = t_cols[0].date_input("PRESCRIPTION DATE", key="DATE")
            start_over = True
            start_over_disabled = False if os.path.exists(config_path) else True
            start_over_choice = t_cols[1].radio(
                "Choose starting point:",
                options=["Start from beginning", "Resume from last step"],
                index=0,  # Default to "Option 2" (index starts at 0),
                key="START-OVER",
                disabled=start_over_disabled
            )
            if start_over_choice == "Resume from last step":
                start_over = False

            adjudication_decision = t_cols[2].radio(
                "Choose adjudication option:",
                options=["Ignore", "Fill Later", "Fill Now", "Finalize Work Order"],
                index=0  # Default to "Option 2" (index starts at 0)
            )                       

            submitted = st.button("Submit")

            # Once form is submitted
            if submitted:

                # Prepare form data to save
                form_data = {
                    "Doctor-Details": {
                        "Title": d_title,
                        "First-Name": d_f_name,
                        "Last-Name": d_l_name,
                        "Suffix": d_suffix,
                        "Phone": d_phone,
                        "Fax": d_fax,
                        "Address": d_address
                    },
                    "Patient-Details": {
                        "First-Name": p_f_name,
                        "Last-Name": p_l_name,
                        "Phone": p_phone,
                        "Gender": p_gender,
                        "DOB": p_dob.strftime('%d/%m/%Y'),
                        "PHN": p_phn,
                        "Address": p_address
                    },
                    "Medicine-Details": medicines_data,
                    "Prescription-Date": date.strftime('%Y-%m-%d'),
                    "Adjudication-Decision": adjudication_decision,
                    "Image-Path": pdf_path
                }

                required_fild = {
                    "Doctor-Details": ["First-Name", "Last-Name"],  # "Phone"
                    "Patient-Details": ["First-Name", "Last-Name", "PHN"],
                    "Medicine-Details": ["Name", "Quantity"]        # "Days"
                }
                missing_errors = []

                for key_data in required_fild:
                    if isinstance(form_data[key_data], list):
                        for med_ix, med_rec in enumerate(form_data[key_data]):
                            for entity in required_fild[key_data]:
                                value = form_data[key_data][med_ix][entity]
                                if not len(value):
                                    missing_errors.append(f"{key_data}_{med_ix+1}_{entity} missing!")
                    else:
                        for entity in required_fild[key_data]:
                            value = form_data[key_data][entity]
                            if not len(value):
                                missing_errors.append(f"{key_data}_{entity} missing!")

                if not len(missing_errors):
                    # Save JSON data locally
                    save_json_data(form_data, pres_path)
                    st.success(f"Form Submitted! Data saved to {pres_path}")

                    if os.path.exists(pres_path):

                        with st.spinner(f"Uploading Data to Kroll, Please Excuse..."):

                            with ProcessPoolExecutor(max_workers=1) as executor:
                                # Submit the automation task to the process pool

                                future = executor.submit(
                                    process_automation, pdf_path, pres_path, config_path, logs_path, start_over
                                )

                                try:
                                    # Wait for the result from the future
                                    result = future.result()  # This will block until the task completes
                                except Exception as e:
                                    # Handle exceptions raised during the task execution
                                    st.error(f"An error occurred during processing: {e}")

                                # Process the result
                                if isinstance(result, dict):  # Check if the result is a dictionary
                                    for key, message in result.items():
                                        if key == "error":
                                            st.error(message)
                                        else:
                                            st.success(message)
                                else:
                                    st.error("Unexpected result format. Expected a dictionary.")

                            st.success(f"Completed, Thank You for Your Patience :-)")

                else:
                    for error in missing_errors:
                        st.error(error)

    with windows_sec[1]:
        with st.expander("Recommendations for smoother and accurate process,"):
            st.info("Screen Resolution should be 1920x1080 (125%), for faster process and better accuracy.")
            st.info("Do not reposition Kroll; keep it in its default position as it is set during startup.")
            st.info("In Patients Search Table - LastName, FirstName and DOB should have proper width")
            st.info("In Doctors Search Table - LastName, FirstName, PROV and Phone should have proper width")
            st.info("In Drugs Search Table - GenericName and Strength should have proper width")
            st.info("In Drugs Alternative Search Table - Manufacture and On-Hand should have proper width")
