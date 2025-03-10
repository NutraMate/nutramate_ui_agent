try:
    from .automation_engine.kroll_upload_prescription import KrollUploadPrescription
except (ImportError, ModuleNotFoundError):
    from automation_engine.kroll_upload_prescription import KrollUploadPrescription


def upload(prescription_folder, start_over=True):
    process_instance = KrollUploadPrescription(prescription_folder, start_over)
    result = process_instance.execute()

    return result
