import os
import requests

import pandas as pd

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STORAGE_FOLDER = os.path.join(BASE_DIR, "storage")
ENV_PATH = os.path.join(BASE_DIR, 'nutramate_ui_agent', '.env')
load_dotenv(dotenv_path=ENV_PATH)
DOCTOR_URL = os.getenv('DOCTOR_DATA')


if __name__ == '__main__':
    doctor_csv_path = os.path.join(STORAGE_FOLDER, "doctors_data.csv")
    if not os.path.exists(doctor_csv_path):
        print("Not able to find:", doctor_csv_path)
        exit()

    try:
        try:
            doctor_data = pd.read_csv(doctor_csv_path)

            # Open the CSV file in binary mode
            with open(doctor_csv_path, 'rb') as file:
                files = {'doctors_list': (doctor_csv_path, file, 'text/csv')}

                # Send the POST request to the API
                response = requests.post(DOCTOR_URL, files=files)

                # Check if the request was successful
                if response.status_code == 201:
                    print("CSV file uploaded successfully.")
                else:
                    print(f"Failed to upload CSV. Status code: {response.status_code}")

                print(response.json())
        except Exception as e:
            print("Exception:", e)
            doctor_data = pd.read_csv(doctor_csv_path, encoding='ISO-8859-1')
            doctor_data.to_csv(doctor_csv_path, index=False)

    except Exception as e:
        print(f"An error occurred: {e}")

