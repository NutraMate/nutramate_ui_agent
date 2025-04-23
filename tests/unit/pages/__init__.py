"""Unit tests for pages."""

import secrets

from nutramate_ui_agent.api import storage


def create_mock_works(
    names: list[str], data_len: int | None = None
) -> list[storage.Work]:
    """Create mock works with the given names.

    :param names: The names of the works to create.
    :param data_len: The length of the data for each work.
    If None, a random length will be generated for each work.

    :returns: The created mock works
    """
    data_lens = [
        data_len if data_len is not None else secrets.randbelow(10) + 1
        for _ in range(len(names))
    ]

    works: list[storage.Work] = []
    for i, work_name in enumerate(names):
        work = storage.Work(
            name=work_name,
            data=storage.create_mock_data(work_name, data_lens[i]),
        )

        work.save()
        assert storage.has(work_name), f"Work '{work_name}' not created"
        works.append(work)

    return works


def get_patch_target(obj: object) -> str:
    """Get the patch target of the given object."""
    if isinstance(obj, property):
        obj = obj.fget

    return f"{obj.__module__}.{obj.__qualname__}"
