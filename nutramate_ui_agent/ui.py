import os
import re
import json
import base64
import logging
import requests
from concurrent.futures import ProcessPoolExecutor

import streamlit as st

from datetime import datetime
from dotenv import load_dotenv


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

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
IMAGE_FOLDER = os.path.join(STORAGE_FOLDER, "prescriptions")
JSON_FOLDER = os.path.join(STORAGE_FOLDER, "annotations")
EXT_FOLDER = os.path.join(STORAGE_FOLDER, "extractions")
PDF_FOLDER = os.path.join(STORAGE_FOLDER, "pdf")

# Create directories if they don't exist
os.makedirs(IMAGE_FOLDER, exist_ok=True)
os.makedirs(JSON_FOLDER, exist_ok=True)
os.makedirs(EXT_FOLDER, exist_ok=True)
os.makedirs(PDF_FOLDER, exist_ok=True)


# Function to save image locally
def save_file(up_file, file_name):
    ext = up_file.name.split(".")[-1]
    file_name = f"{file_name}.{ext}"
    file_path = os.path.join(IMAGE_FOLDER, file_name)
    with open(file_path, "wb") as pdf_f:
        pdf_f.write(uploaded_file.getbuffer())

    return file_path


# Function to save JSON data locally
def save_json_data(data, file_name, folder="json"):

    pdf_loc = ""
    if "PDF" in data.keys():
        pdf_base64 = data.get("PDF", "").strip()
        if len(pdf_base64):
            pdf_data = base64.b64decode(pdf_base64)

            pdf_name = f"{file_name}.pdf"
            pdf_loc = os.path.join(PDF_FOLDER, pdf_name)

            with open(pdf_loc, 'wb') as pdf_file:
                pdf_file.write(pdf_data)

        data.pop("PDF", None)

    file_name = f"{file_name}.json"
    file_path = os.path.join(JSON_FOLDER, file_name) if folder == "json" else os.path.join(EXT_FOLDER, file_name)
    with open(file_path, "w") as fd:
        json.dump(data, fd, indent=4)

    return file_path, pdf_loc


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
                    "Quantity": "",
                    "Refills": "",
                    "Days": "",
                    "Route": "",
                    "Start-Date": "",
                    "End-Date": "",
                }
            ],
        }


def check_server_status():
    try:
        url = os.getenv('RXS_EXTRACTOR_URL')
        response = requests.get(url)
        if response.status_code == 200:
            return True
    except requests.exceptions.RequestException as e:
        st.write(f"An error occurred: {e}")
        return False
    return False


def process_prescription_on_server(file_path):
    try:
        url = os.getenv('RXS_EXTRACTOR_URL')

        # Open the file in binary mode and send it as a POST request
        with open(file_path, 'rb') as file:
            files = {'prescription_file': file}
            response = requests.post(url, files=files)

        if response.status_code == 201:
            try:
                return response.json()
            except ValueError:
                st.write("Error: The server did not return valid JSON.")
                return None
        else:
            st.write(f"Error: Failed to upload file. Status code: {response.status_code}")
            st.write(response.json())
            return None
    except Exception as e:
        st.write(f"An error occurred: {e}")
        return None


def process_automation(img_path, prs_path):
    from modules import UIAgent
    from script import ProcessPrescription

    ui_agent_obj = UIAgent()

    try:
        # Execute the ProcessPrescription task
        process_rs = ProcessPrescription(img_path, prs_path, ui_agent_obj).execute()

        return process_rs

    except Exception as e:
        return {"error": str(e)}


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

    sample_name, image_path, pres_path, ext_path, pdf_path = ["" for _ in range(0, 5)]

    windows_sec = st.columns([2, 3])
    with windows_sec[1]:
        st.title("NutraMateAI")

        # Upload Section
        uploaded_file = st.file_uploader("Upload Prescription",
                                         type=["pdf", "tiff", "tif", "png", "jpg", "jpeg"])

        if uploaded_file is not None:

            # Display the image on the left
            sample_name = uploaded_file.name.split(".")[0]
            image_path = save_file(uploaded_file, sample_name)
            pres_path = os.path.join(JSON_FOLDER, f"{sample_name}.json")
            ext_path = os.path.join(EXT_FOLDER, f"{sample_name}.json")
            pdf_path = os.path.join(PDF_FOLDER, f"{sample_name}.pdf")

            if os.path.exists(pres_path):
                os.remove(pres_path)

            if check_server_status():
                upload_to_server = st.button("Upload Prescription for Extraction")
                if upload_to_server:
                    with st.spinner(f"Processing Prescription..."):
                        pres_data = process_prescription_on_server(image_path)

                        if pres_data:
                            json_path, pdf_path = save_json_data(pres_data, sample_name, folder="ext")
                            st.success(f"Prescription Data saved to {json_path}")
                        else:
                            st.error(f"Unable to process, some error occurred!")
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

                    match = re.match(r"^(\d+)", mr_qty)
                    mr_qty = match.group(1) if match and len(match.groups()) >= 1 else ""

                    match = re.match(r"^(\d+)", mr_refills)
                    mr_refills = match.group(1) if match and len(match.groups()) >= 1 else ""

                    if len(mr_qty) and len(mr_refills):
                        mr_total_qty = int(mr_qty) + int(mr_refills)
                    elif len(mr_qty):
                        mr_total_qty = int(mr_qty)

                    mr_special_case = pres_json_data["Medicine-Details"][i]["Special_Case"]
                    mr_additional_step = pres_json_data["Medicine-Details"][i]["Additional_Action"]
                    if mr_special_case:
                        st.warning(f"** Rx is in Special Case, please check the Disp Qty ({mr_additional_step}).")
                else:
                    mr_name, mr_stg, mr_form, mr_sig, mr_qty, mr_refills, mr_days, mr_route = ["" for _ in range(0, 8)]
                    mr_total_qty = 0
                    mr_special_case = False
                    mr_additional_step = ""
                    m_sub = False

                mr_days = ""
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

                if len(m_quantity) and len(m_refills):
                    mr_total_qty = int(m_quantity) + int(m_refills)
                elif len(m_quantity):
                    mr_total_qty = int(m_quantity)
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
            judication_decision = t_cols[2].radio(
                "Choose a judication option:",
                options=["Ignore", "Fill Later", "Fill Now"],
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
                        "DOB": p_dob.strftime('%Y-%m-%d'),
                        "PHN": p_phn,
                        "Address": p_address
                    },
                    "Medicine-Details": medicines_data,
                    "Prescription-Date": date.strftime('%Y-%m-%d'),
                    "Judication-Decision": judication_decision,
                    "Image-Path": image_path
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
                    json_path, _ = save_json_data(form_data, sample_name)
                    st.success(f"Form Submitted! Data saved to {json_path}")

                    if os.path.exists(pres_path):

                        with st.spinner(f"Uploading Data to Kroll, Please Excuse..."):

                            with ProcessPoolExecutor(max_workers=1) as executor:
                                # Submit the automation task to the process pool
                                future = executor.submit(process_automation, image_path, pres_path)

                                try:
                                    # Wait for the result from the future
                                    result = future.result()  # This will block until the task completes
                                except Exception as e:
                                    # Handle exceptions raised during the task execution
                                    st.error(f"An error occurred during processing: {e}")
                                else:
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
