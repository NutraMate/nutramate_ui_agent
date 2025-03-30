"""Unit tests."""

import secrets

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.components import inputs


def create_data(work_name: str, data_len: int) -> list[storage.Data]:
    """Create data for a work.

    :param data_len: The length of the data to create.

    :returns: The created data
    """
    return [
        storage.Data(
            name=str(i),
            work_name=work_name,
            prescription_file=inputs.File(
                name=str(i), data=b"invalid", size=5, type_="application/pdf"
            ),
            corrected_prescription_file=inputs.File(
                name=storage.get_sample_path(work_name, data_name=str(i)).name,
                data=b"invalid",
                size=5,
                type_="application/pdf",
            ),
        )
        for i in range(data_len)
    ]


def create_works(names: list[str], data_len: int | None = None) -> list[storage.Work]:
    """Create works with the given names.

    :param names: The names of the works to create.
    :param data_len: The length of the data for each work.
    If None, a random length will be generated for each work.

    :returns: The created works
    """
    data_lens = [
        data_len if data_len is not None else secrets.randbelow(10) + 1
        for _ in range(len(names))
    ]

    works = []
    for i, work_name in enumerate(names):
        work = storage.Work(
            name=work_name,
            data=create_data(work_name, data_lens[i]),
        )

        work.save()
        assert storage.has(work_name), f"Work '{work_name}' not created"
        works.append(work)

    return works
