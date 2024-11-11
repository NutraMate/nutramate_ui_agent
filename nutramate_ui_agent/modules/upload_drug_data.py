import os
import requests

import pandas as pd

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STORAGE_FOLDER = os.path.join(BASE_DIR, "storage")
ENV_PATH = os.path.join(BASE_DIR, 'nutramate_ui_agent', '.env')
load_dotenv(dotenv_path=ENV_PATH)
DRUG_URL = os.getenv('DRUG_DATA')


if __name__ == '__main__':
    drug_csv_path = os.path.join(STORAGE_FOLDER, "drugs_data.csv")
    if not os.path.exists(drug_csv_path):
        print("Not able to find:", drug_csv_path)
        exit()

    try:
        try:
            drug_data = pd.read_csv(drug_csv_path)

            chunk_size = 1000  # Number of rows per chunk
            for i, chunk in enumerate(pd.read_csv(drug_csv_path, chunksize=chunk_size)):
                i += 1
                chunk_path = os.path.join(STORAGE_FOLDER, f"drug_chunk_{i}.csv")
                print(f"Chunk Size ({chunk_path})", chunk.shape)
                chunk.to_csv(chunk_path, index=False)

                # Open the CSV file in binary mode
                with open(chunk_path, 'rb') as file:
                    files = {'drugs_list': (chunk_path, file, 'text/csv')}

                    # Send the POST request to the API
                    response = requests.post(DRUG_URL, files=files)

                    # Check if the request was successful
                    if response.status_code == 201:
                        print("CSV file uploaded successfully.")
                    else:
                        print(f"Failed to upload CSV. Status code: {response.status_code}")

                    print("Response:", response.json())

                os.remove(chunk_path)
        except Exception as e:
            print("Exception:", e)
            drug_data = pd.read_csv(drug_csv_path, encoding='ISO-8859-1')
            drug_data.to_csv(drug_csv_path, index=False)

    except Exception as e:
        print(f"An error occurred: {e}")
