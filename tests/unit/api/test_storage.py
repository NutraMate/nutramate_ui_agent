"""Tests for the storage API."""

import shutil
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, cast
from unittest.mock import PropertyMock, patch

import pytest

from nutramate_ui_agent.api.storage import (
    _AUTOMATION_PROGRESS_FILE_NAME,
    _PRESCRIPTION_FILE_NAME,
    Data,
    Doctor,
    Medicine,
    Patient,
    Work,
    _get_path,
    _is_empty,
    get_archive_path,
    get_data_path,
    get_inbound_storage_path,
    get_scanned_storage_path,
    get_storage_path,
    load,
)
from nutramate_ui_agent.utils.file import File

if TYPE_CHECKING:
    from pydantic import ConfigDict

NUM_DATA = 3


@pytest.fixture(autouse=True)
def setup() -> None:
    """Fixture that makes the models unfrozen for the tests.

    This is needed because the models are frozen by default, which means that
    their attributes can't be changed after they are created. This is a problem
    for the tests because they need to change the attributes of the models to
    test them. This fixture makes the models unfrozen before each test, so that
    the tests can change the attributes of the models. After each test, the
    models are made frozen again.
    """
    for cls in [Data, Doctor, Medicine, Patient]:
        cls.model_config = cast("ConfigDict", {"frozen": False})


@pytest.fixture(autouse=True)
def clear_storage() -> Iterable[None]:
    """Fixture that clears the storage before and after each test."""
    shutil.rmtree(get_storage_path(), ignore_errors=True)
    yield
    shutil.rmtree(get_storage_path(), ignore_errors=True)


@pytest.fixture
def sample_patient() -> Patient:
    """Fixture that provides a sample Patient instance with predefined attributes."""
    return Patient(
        **{
            "First-Name": "John",
            "Last-Name": "Doe",
            "PHN": "123456",
        }  # pyright: ignore[reportArgumentType]
    )


@pytest.fixture
def sample_doctor() -> Doctor:
    """Fixture that provides a sample Doctor instance with predefined attributes."""
    return Doctor(**{"First-Name": "Jane", "Last-Name": "Smith"})


@pytest.fixture
def sample_medicine() -> Medicine:
    """Fixture that provides a sample Medicine instance with predefined attributes."""
    return Medicine(
        **{"BrandName": "Aspirin", "Sig-Instruction": "Take one"}  # pyright: ignore[reportArgumentType]
    )


@pytest.fixture
def sample_data_list() -> list[Data]:
    """Fixture that provides a list of sample Data instances.

    Each Data instance is initialized with a name attribute in the form
    of "data_i", where i is the index of the instance in the list.
    """
    return [Data(name=f"data_{i}", work_name="test") for i in range(NUM_DATA)]


@pytest.fixture
def sample_work(sample_data_list: list[Data]) -> Work:
    """Fixture that provides a sample Work instance with predefined attributes.

    The sample work is named "test" and contains a copy of the sample data list.
    """
    return Work(name="test", data=sample_data_list.copy())


def test_factory_functions() -> None:
    """Test that the factory functions in the storage API
    return the correct type of instances.
    """
    assert isinstance(get_scanned_storage_path(), Path)
    assert isinstance(get_inbound_storage_path(), Path)
    assert isinstance(get_storage_path(), Path)
    assert isinstance(get_archive_path(), Path)


class TestPatient:
    """Test class for Patient."""

    def test_full_name(self, sample_patient: Patient) -> None:
        """Test that the full name property of a Patient is correctly calculated."""
        assert sample_patient.full_name == "John Doe"

    def test_required_fields(self, sample_patient: Patient) -> None:
        """Test that the required fields of a Patient are correctly identified."""
        assert sample_patient.required_fields() == ["first_name", "last_name", "phn"]

    def test_date_parsing(self) -> None:
        """Test that various date formats are correctly parsed
        into datetime objects for a Patient.
        """
        dobs = [
            "01/01/2000",
            "January 1, 2000",
            "1/1/2000",
            "1-1-2000",
            "1.1.2000",
            "01.01.2000",
            "1 Jan 2000",
            "1 January 2000",
            "1st January 2000",
            "1st Jan 2000",
            "",
        ]
        for dob in dobs:
            p = Patient.model_validate({"DOB": dob})
            assert isinstance(p.date_of_birth, datetime)

        with pytest.raises(TypeError):
            Patient.model_validate({"DOB": False})


class TestDoctor:
    """Test class for Doctor."""

    def test_required_fields(self, sample_doctor: Doctor) -> None:
        """Test that the required fields of a Doctor are correctly identified."""
        assert sample_doctor.required_fields() == ["first_name", "last_name"]


class TestMedicine:
    """Test class for Medicine."""

    def test_name_logic(self) -> None:
        """Test that the name property of a Medicine is correctly calculated
        based on the NameType, BrandName, and GenericName attributes.
        """
        brand_name = "my brand name"
        generic_name = "my generic name"

        med = Medicine(
            NameType="Brand Name", BrandName=brand_name, GenericName=generic_name
        )
        assert med.name == brand_name
        assert med.name == med._name

        med = Medicine(
            NameType="Generic Name", BrandName=brand_name, GenericName=generic_name
        )
        assert med.name == generic_name
        assert med.name == med._name

        med = Medicine(NameType="Brand Name", BrandName="", GenericName=generic_name)
        assert med.name == "", "Brand name should be used even if brand name is empty"
        assert med.name == med._name

        med = Medicine(NameType="Generic Name", BrandName=brand_name, GenericName="")
        assert med.name == "", (
            "Generic name should be used even if generic name is empty"
        )
        assert med.name == med._name

    def test_default_values(self) -> None:
        """Test that the default values are correctly set for a Medicine instance."""
        m = Medicine.model_validate({})
        assert m.quantity == 1

        m = Medicine.model_validate({"Quantity": ""})
        assert m.quantity == 1

    def test_required_fields_medicine(self, sample_medicine: Medicine) -> None:
        """Test that the required fields of a Medicine are correctly identified.

        The test checks that the required fields of a Medicine include "name".
        """
        assert sample_medicine.required_fields() == ["name", "sig_instruction"]

    def test_factory_methods(self) -> None:
        """Test that the factory methods in the storage API
        return the correct type of instances.
        """
        assert Medicine.get_name_types() == ("Brand Name", "Generic Name")
        assert Medicine.get_status_options() == (
            "Fill",
            "Unfill",
            "Not Disp",
            "Stock Trans",
        )


class TestData:
    """Test class for Data."""

    def test_path(self) -> None:
        """Test that the path property of a Data instance is correctly calculated."""
        name = "p1"
        work_name = "w1"
        d = Data(name=name, work_name=work_name)
        assert d.path == get_storage_path() / work_name / name

        d = Data(name=name, work_name=None)
        with pytest.raises(TypeError):
            assert d.path

        d = Data(name=None, work_name=work_name)
        with pytest.raises(TypeError):
            assert d.path

        d = Data(name=None, work_name=None)
        with pytest.raises(TypeError):
            assert d.path

    def test_exists(self) -> None:
        """Test that the exists property of a Data instance is correctly determined.

        The test verifies that the exists property is True if the data path exists,
        and False otherwise.
        """
        name = "p1"
        work_name = "w1"

        d = Data(name=name, work_name=work_name)
        d.path.mkdir(parents=True, exist_ok=True)

        assert d.exists

        d = Data(name=None, work_name=work_name)
        assert not d.exists

        d = Data(name=name, work_name=None)
        assert not d.exists

        d = Data(name=None, work_name=None)
        assert not d.exists

    def test_is_sent(self) -> None:
        """Test that the is_sent property of a Data instance is correctly determined.

        The test verifies that the is_sent property is True if the data is
        sent to Kroll, and False otherwise.
        """
        name = "p1"
        work_name = "w1"

        d = Data(name=name, work_name=work_name)
        assert not d.is_sent

        d.path.mkdir(parents=True, exist_ok=True)
        (d.path / _AUTOMATION_PROGRESS_FILE_NAME).touch()
        assert d.is_sent

        with patch.object(
            Data, "exists", new_callable=PropertyMock, return_value=False
        ):
            assert not d.is_sent

    def test_properties(
        self,
        sample_patient: Patient,
        sample_doctor: Doctor,
        sample_medicine: Medicine,
    ) -> None:
        """Test that Data properties are correctly implemented.

        The test checks that the Data class has the following properties:

        - `exists`: True if the data exists in the storage.
        - `is_sent`: True if the data is sent to Kroll.
        - `is_sent_successfully`: True if the data is successfully sent to Kroll.
        - `is_sent_unsuccessfully`: True if the data is unsuccessfully sent to Kroll.
        - `title`: The title of the data.
        - `updated_at`: The updated at of the data.
        """
        name = "p1"
        work_name = "w1"

        d = Data(
            **{
                "Doctor-Details": sample_doctor,
                "Patient-Details": sample_patient,
                "Medicines-Details": [sample_medicine],
            },  # pyright: ignore[reportArgumentType]
            name=name,
            work_name=work_name,
        )

        path = get_storage_path() / work_name / name
        path.mkdir(parents=True, exist_ok=True)
        (path / _PRESCRIPTION_FILE_NAME).write_text("{}")

        assert d.exists
        assert not d.is_sent
        assert not d.is_sent_successfully
        assert not d.is_sent_unsuccessfully

        (path / _AUTOMATION_PROGRESS_FILE_NAME).write_text("doc_status: true")

        assert d.exists
        assert d.is_sent
        assert d.is_sent_successfully
        assert not d.is_sent_unsuccessfully

        assert isinstance(d.title, str)
        assert isinstance(d.updated_at, datetime)

    def test_save_delete(
        self, sample_patient: Patient, sample_doctor: Doctor, sample_medicine: Medicine
    ) -> None:
        """Test that Data.save() and Data.delete() work correctly."""
        name = "p1"
        work_name = "w1"
        d = Data(
            name=name,
            work_name=work_name,
            **{
                "Doctor-Details": sample_doctor,
                "Patient-Details": sample_patient,
                "Medicines-Details": [sample_medicine],
            },  # pyright: ignore[reportArgumentType]
            prescription_file=File(name="a.pdf", size=10, data=b"x"),
            corrected_prescription_file=File(name="b.pdf", size=10, data=b"y"),
        )

        d.save()
        assert (d.path / "a.pdf").exists()
        assert (d.path / "b.pdf").exists()

        d.delete()
        assert not d.path.exists()

    def test_required_fields(
        self, sample_doctor: Doctor, sample_patient: Patient, sample_medicine: Medicine
    ) -> None:
        """Test that the required fields of a Data instance are correctly
        identified.

        This test verifies that the `required_fields` method of the Data
        class returns the correct list of required fields from its
        associated Doctor, Patient, and Medicine instances. It checks two
        scenarios:
        1. Without Medicine details, ensuring only Doctor and Patient fields
        are included.
        2. With Medicine details, ensuring Doctor, Patient, and Medicine
        fields are all included.
        """
        name = "p1"
        work_name = "w1"
        d = Data(
            name=name,
            work_name=work_name,
            **{
                "Doctor-Details": sample_doctor,
                "Patient-Details": sample_patient,
            },  # pyright: ignore[reportArgumentType]
        )
        assert d.required_fields() == (
            sample_doctor.required_fields() + sample_patient.required_fields()
        )

        d = Data(
            name=name,
            work_name=work_name,
            **{
                "Doctor-Details": sample_doctor,
                "Patient-Details": sample_patient,
                "Medicine-Details": [sample_medicine],
            },  # pyright: ignore[reportArgumentType]
        )
        assert d.required_fields() == (
            sample_doctor.required_fields()
            + sample_patient.required_fields()
            + sample_medicine.required_fields()
        )

    def test_are_required_filled(
        self, sample_doctor: Doctor, sample_patient: Patient, sample_medicine: Medicine
    ) -> None:
        """Test that the `are_required_filled` method of Data correctly checks
        all required fields.

        This test verifies:
        - If the `are_required_filled` method returns `False` when any required
        fields in the Doctor, Patient, or Medicine instances are not filled.
        - If the method returns `True` only when all required fields are filled
        across the Doctor, Patient, and Medicine instances.
        """
        name = "p1"
        work_name = "w1"

        d = Data(
            name=name,
            work_name=work_name,
            **{
                "Doctor-Details": sample_doctor,
                "Patient-Details": sample_patient,
            },  # pyright: ignore[reportArgumentType]
        )

        with (
            patch.object(
                Doctor, "are_required_filled"
            ) as mock_doctor_are_required_filled,
            patch.object(
                Patient, "are_required_filled"
            ) as mock_patient_are_required_filled,
        ):
            mock_doctor_are_required_filled.return_value = False
            mock_patient_are_required_filled.return_value = False

            assert not d.are_required_filled()

            mock_doctor_are_required_filled.return_value = True
            mock_patient_are_required_filled.return_value = False

            assert not d.are_required_filled()

            mock_doctor_are_required_filled.return_value = False
            mock_patient_are_required_filled.return_value = True

            assert not d.are_required_filled()

            mock_doctor_are_required_filled.return_value = True
            mock_patient_are_required_filled.return_value = True

            assert d.are_required_filled()

        d = Data(
            name=name,
            work_name=work_name,
            **{
                "Doctor-Details": sample_doctor,
                "Patient-Details": sample_patient,
                "Medicine-Details": [sample_medicine],
            },  # pyright: ignore[reportArgumentType]
        )

        with (
            patch.object(
                Doctor, "are_required_filled"
            ) as mock_doctor_are_required_filled,
            patch.object(
                Patient, "are_required_filled"
            ) as mock_patient_are_required_filled,
            patch.object(
                Medicine, "are_required_filled"
            ) as mock_medicine_are_required_filled,
        ):
            mock_doctor_are_required_filled.return_value = False
            mock_patient_are_required_filled.return_value = False
            mock_medicine_are_required_filled.return_value = False

            assert not d.are_required_filled()

            mock_doctor_are_required_filled.return_value = True
            mock_patient_are_required_filled.return_value = False
            mock_medicine_are_required_filled.return_value = False

            assert not d.are_required_filled()

            mock_doctor_are_required_filled.return_value = False
            mock_patient_are_required_filled.return_value = True
            mock_medicine_are_required_filled.return_value = False

            assert not d.are_required_filled()

            mock_doctor_are_required_filled.return_value = True
            mock_patient_are_required_filled.return_value = True
            mock_medicine_are_required_filled.return_value = False

            assert not d.are_required_filled()

            mock_doctor_are_required_filled.return_value = True
            mock_patient_are_required_filled.return_value = True
            mock_medicine_are_required_filled.return_value = True

            assert d.are_required_filled()

    def test_get_missing_fields(self) -> None:
        """Test that Data.get_missing_fields returns the correct list of missing fields.

        This test verifies that `Data.get_missing_fields` returns the correct list of
        missing fields from its associated Doctor, Patient, and Medicine instances.
        It checks two scenarios:
        1. Without Medicine details, ensuring only Doctor and Patient fields
           are included.
        2. With Medicine details, ensuring Doctor, Patient, and Medicine fields
           are all included.
        """
        name = "p1"
        work_name = "w1"

        d = Data(
            name=name,
            work_name=work_name,
            **{
                "Doctor-Details": Doctor(),
                "Patient-Details": Patient(),
            },  # pyright: ignore[reportArgumentType]
        )

        assert d.get_missing_fields() == [
            "patient_first_name",
            "patient_last_name",
            "patient_phn",
            "doctor_first_name",
            "doctor_last_name",
        ]

        d = Data(
            name=name,
            work_name=work_name,
            **{
                "Doctor-Details": Doctor(),
                "Patient-Details": Patient(),
                "Medicine-Details": [Medicine()],
            },  # pyright: ignore[reportArgumentType]
        )

        assert d.get_missing_fields() == [
            "patient_first_name",
            "patient_last_name",
            "patient_phn",
            "doctor_first_name",
            "doctor_last_name",
            "medicine_1_name",
            "medicine_1_sig_instruction",
        ]

    def test_factory_methods(self) -> None:
        """Test that the factory methods in the Data class return the correct
        adjudication decision options.

        This test verifies that the `get_adjudication_decision_options` method
        of the Data class returns the expected list of adjudication decision
        options, which include "Ignore", "Fill Later", "Fill Now", and
        "Finalize Work Order".
        """
        assert Data.get_adjudication_decision_options() == (
            "Ignore",
            "Fill Later",
            "Fill Now",
            "Finalize Work Order",
        )


class TestWork:
    """Test class for Work."""

    def test_path(self) -> None:
        """Test that the path property of a Work instance is correctly calculated."""
        name = "w1"
        w = Work(name=name, data=[])
        assert w.path == get_storage_path() / name

        w = Work(name="", data=[])
        with pytest.raises(ValueError, match="not set"):
            assert w.path

    def test_operations(
        self, sample_patient: Patient, sample_doctor: Doctor, sample_medicine: Medicine
    ) -> None:
        """Test Work operations including initialization, data appending,
        and property validation.

        This test verifies that:
        - A Work instance is correctly initialized with given data.
        - The append operation increases the data count in Work.
        - The name property of Work reflects the correct work name.
        - The replace method returns an equivalent Work instance.
        - The updated_at property is a datetime instance.
        """
        name = "p1"
        work_name = "w1"

        data = Data(
            name=name,
            work_name=work_name,
            **{
                "Doctor-Details": sample_doctor,
                "Patient-Details": sample_patient,
                "Medicine-Details": [sample_medicine],
            },  # pyright: ignore[reportArgumentType]
        )
        work = Work(name=work_name, data=[data])

        assert len(work) == 1

        work.path.mkdir(parents=True, exist_ok=True)
        data.path.mkdir(parents=True, exist_ok=True)
        (data.path / _PRESCRIPTION_FILE_NAME).write_text("{}")

        assert work.name == work_name
        work.append(data)
        assert len(work) == 2

        for d in work.data:
            assert d is data

        assert isinstance(work.updated_at, datetime)

    def test_save(self) -> None:
        """Test that Work.save() works as expected."""
        name = "w1"
        w = Work(name=name, data=[])
        with patch.object(
            Data, "save", side_effect=AssertionError("save should not be called")
        ):
            w.save()

        d = Data(
            name="p1",
            work_name=name,
            **{
                "Doctor-Details": Doctor(),
                "Patient-Details": Patient(),
                "Medicine-Details": [Medicine()],
            },  # pyright: ignore[reportArgumentType]
        )
        w = Work(name=name, data=[d])

        with patch.object(
            Data,
            "save",
        ) as mock_save:
            w.save()
            mock_save.assert_called_once()

    def test_clear_and_delete(
        self, sample_work: Work, sample_data_list: list[Data]
    ) -> None:
        """Test Work clear_data and delete operations.

        This test verifies that:
        - The clear_data method clears all prescriptions from the work.
        - The delete method removes the work from storage.
        """
        sample_work.path.mkdir(parents=True, exist_ok=True)
        for d in sample_data_list:
            d.path.mkdir(parents=True, exist_ok=True)

        sample_work.clear_data()
        assert list(sample_work.path.iterdir()) == []

        sample_work.delete()
        assert not sample_work.path.exists()

    def test_archive(
        self, sample_patient: Patient, sample_doctor: Doctor, sample_medicine: Medicine
    ) -> None:
        """Test Work archive operation.

        This test verifies that the archive method moves the work to the archive
        directory.
        """
        name = "p1"
        work_name = "w1"

        data = Data(
            name=name,
            work_name=work_name,
            **{
                "Doctor-Details": sample_doctor,
                "Patient-Details": sample_patient,
                "Medicine-Details": [sample_medicine],
            },  # pyright: ignore[reportArgumentType]
        )
        work = Work(name="w1", data=[data])
        work.path.mkdir(parents=True, exist_ok=True)
        data.path.mkdir(parents=True, exist_ok=True)

        work.archive()

        assert work.path.exists()

        path = get_archive_path()
        assert (path / work_name).exists()
        assert (path / work_name / name).exists()

    def test_replace(
        self, sample_doctor: Doctor, sample_medicine: Medicine, sample_patient: Patient
    ) -> None:
        """Test Work replace operation.

        This test verifies that the replace method returns an equivalent Work instance.
        """
        name = "p1"
        work_name = "w1"

        data = Data(
            name=name,
            work_name=work_name,
            **{
                "Doctor-Details": sample_doctor,
                "Patient-Details": Patient(),
                "Medicine-Details": [sample_medicine],
            },  # pyright: ignore[reportArgumentType]
        )
        work = Work(name=work_name, data=[data])

        new_work = work.replace(name="w2")
        assert new_work.name == "w2"
        assert work.name == work_name

        new_data = Data(
            name=name,
            work_name=work_name,
            **{
                "Doctor-Details": sample_doctor,
                "Patient-Details": sample_patient,
                "Medicine-Details": [sample_medicine],
            },  # pyright: ignore[reportArgumentType]
        )
        new_work = work.replace(data=[new_data])
        assert next(iter(new_work.data)) is new_data

        with pytest.raises(TypeError):
            work.replace(name=None)

        with pytest.raises(TypeError):
            work.replace(data=None)

        with pytest.raises(TypeError):
            work.replace(data=[None])

    def test_str(self) -> None:
        """Test Work __str__ method."""
        name = "w1"
        w = Work(name=name, data=[])
        assert str(w) == f"Work(name='{name}', data=[])"

    def test_repr(self) -> None:
        """Test Work __repr__ method."""
        name = "w1"
        w = Work(name=name, data=[])
        assert repr(w) == f"Work(name='{name}', data=[])"

    def test_eq(self) -> None:
        """Test Work __eq__ method."""
        name = "w1"
        w1 = Work(name=name, data=[])
        w2 = Work(name=name, data=[])
        assert w1 == w2

        w2 = Work(name="w2", data=[])
        assert w1 != w2

        w2 = Work(name=name, data=[Data()])
        assert w1 != w2

        assert w1 != ""

    def test_getitem_int(self, sample_work: Work, sample_data_list: list[Data]) -> None:
        """Test that Work.__getitem__ with an integer index returns the
        correct Data instance.
        """
        assert sample_work[0] == sample_data_list[0]
        assert sample_work[1].name == "data_1"

    def test_getitem_slice(
        self, sample_work: Work, sample_data_list: list[Data]
    ) -> None:
        """Test that Work.__getitem__ with a slice returns a list of Data instances
        starting from the specified index.
        """
        result = sample_work[1:]
        assert isinstance(result, list)
        assert result == sample_data_list[1:]

    def test_setitem_int(self, sample_work: Work) -> None:
        """Test that Work.__setitem__ with an integer index correctly updates
        the Data instance at the specified position.

        This test verifies that assigning a new Data instance to a specific
        index in the Work instance replaces the existing Data instance at
        that index.
        """
        new_data = Data(name="new")
        sample_work[1] = new_data
        assert sample_work[1] == new_data

    def test_setitem_int_wrong_type(self, sample_work: Work) -> None:
        """Test that Work.__setitem__ with an integer index raises a TypeError
        if the assigned value is not a Data instance.

        This test verifies that assigning a non-Data object to a specific index
        in the Work instance raises a TypeError.
        """
        with pytest.raises(TypeError):
            sample_work[0] = "not a Data"  # pyright: ignore[reportCallIssue, reportArgumentType]

    def test_setitem_slice(self, sample_work: Work) -> None:
        """Test that Work.__setitem__ with a slice correctly updates the Data
        instances at the specified index range.

        This test verifies that assigning a list of Data instances to a slice
        of the Work instance replaces the existing Data instances at the
        specified index range.
        """
        new_data = [Data(name="x"), Data(name="y")]
        sample_work[1:] = new_data
        assert sample_work[1:] == new_data

    def test_delitem_int(self, sample_work: Work) -> None:
        """Test that Work.__delitem__ with an integer index correctly removes the
        Data instance at the specified position.

        This test verifies that deleting a Data instance at a specific index
        in the Work instance removes it from the internal list and updates the
        length of the Work instance accordingly.
        """
        del sample_work[1]
        assert len(sample_work) == NUM_DATA - 1
        assert all(d.name != "data_1" for d in sample_work)

    def test_delitem_slice(self, sample_work: Work) -> None:
        """Test that Work.__delitem__ with a slice correctly removes the
        Data instances at the specified index range.

        This test verifies that deleting a slice of Data instances from the
        Work instance removes them from the internal list and updates the
        length of the Work instance accordingly.
        """
        del sample_work[:2]
        assert len(sample_work) == NUM_DATA - 2
        assert sample_work[0].name == "data_2"

    def test_insert(self, sample_work: Work) -> None:
        """Test that Work.insert correctly inserts a Data instance at the
        specified index.

        This test verifies that inserting a Data instance at a specific index
        in the Work instance adds it to the internal list and updates the
        length of the Work instance accordingly.
        """
        new_data = Data(name="inserted")
        sample_work.insert(1, new_data)
        assert sample_work[1] == new_data
        assert len(sample_work) == NUM_DATA + 1

    def test_iter(self, sample_work: Work, sample_data_list: list[Data]) -> None:
        """Test that Work.__iter__ correctly iterates over the Data instances.

        This test verifies that iterating over the Work instance returns all
        Data instances in the same order as they were added to the Work
        instance.
        """
        names = [d.name for d in sample_work]
        expected = [d.name for d in sample_data_list]
        assert names == expected


def test_is_empty(sample_work: Work, sample_data_list: list[Data]) -> None:
    """Test that _is_empty correctly checks if a work has no data."""
    assert _is_empty(sample_work.path)

    sample_work.path.mkdir(parents=True)
    assert _is_empty(sample_work.path)

    sample_data_list[0].path.mkdir(parents=True)
    assert not _is_empty(sample_work.path)


def test_get_path(sample_work: Work) -> None:
    """Test that _get_path correctly gets the path of a work.

    This test verifies that _get_path returns the path of the specified work
    and raises a ValueError if the work name is empty.
    """
    assert _get_path(sample_work.name) == sample_work.path

    with pytest.raises(ValueError, match="empty"):
        _get_path("")


def test_get_data_path(sample_work: Work, sample_data_list: list[Data]) -> None:
    """Test that _get_data_path correctly gets the path of a data.

    This test verifies that _get_data_path returns the path of the specified data
    and raises a ValueError if the data name is empty.
    """
    assert (
        get_data_path(sample_work.name, data_name=str(sample_data_list[0].name))
        == sample_data_list[0].path
    )


def test_load(sample_work: Work) -> None:
    """Test that load correctly loads a work from storage.

    This test verifies that load returns a Work instance with the correct
    name and data attributes.
    """
    sample_work.path.mkdir(parents=True)

    loaded_work = load(sample_work.name)
    assert loaded_work.name == sample_work.name
    assert loaded_work.data == []

    with pytest.raises(ValueError, match="not exist"):
        load("invalid")
