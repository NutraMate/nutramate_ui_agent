"""File system API."""

import base64

from solara import Path

from nutramate_ui_agent.api.agent.command import command

__all__ = [
    "exists",
    "is_file",
    "listdir",
    "mkdir",
    "read_bytes",
    "read_text",
    "remove",
    "write_bytes",
    "write_text",
]


@command
async def _root_dir() -> str: ...


async def root_dir() -> Path:
    """Get the root directory of the file system.

    :returns: The root directory of the file system.
    """
    return Path(await _root_dir())


@command
async def _read_text(path: str) -> str: ...


async def read_text(path: Path) -> str:
    """Read the contents of a text file.

    :param path: The path to the file to read.
    :returns: The contents of the file.
    """
    return await _read_text(str(path))


@command
async def _read_bytes(path: str) -> str: ...


async def read_bytes(path: Path) -> bytes:
    """Read the contents of a binary file.

    :param path: The path to the file to read.
    :returns: The contents of the file.
    """
    return base64.b64decode(await _read_bytes(str(path)))


@command
async def _write_text(path: str, text: str) -> None: ...


async def write_text(path: Path, text: str) -> None:
    """Write text to a file.

    :param path: The path to the file where the text will be written.
    :param text: The text content to write to the file.
    """
    await _write_text(str(path), text)


@command
async def _write_bytes(path: str, data: str) -> None: ...


async def write_bytes(path: Path, data: bytes) -> None:
    """Write binary data to a file.

    :param path: The path to the file where the data will be written.
    :param data: The binary data to write to the file.
    """
    await _write_bytes(str(path), base64.b64encode(data).decode())


@command
async def _exists(path: str) -> bool: ...


async def exists(path: Path) -> bool:
    """Check if the given path exists.

    :param path: The path to check.
    :returns: True if the path exists, False otherwise.
    """
    return await _exists(str(path))


@command
async def _is_file(path: str) -> bool: ...


async def is_file(path: Path) -> bool:
    """Check if the given path is a file.

    :param path: The path to check.
    :returns: True if the path is a file, False otherwise.
    """
    return await _is_file(str(path))


async def is_dir(path: Path) -> bool:
    """Check if the given path is a directory.

    :param path: The path to check.
    :returns: True if the path is a directory, False otherwise.
    """
    return not await is_file(path)


@command
async def _listdir(path: str) -> list[str]: ...


async def listdir(path: Path) -> list[Path]:
    """Return a list of files and directories in the given path.

    :param path: The path to list the contents of.
    :returns: A list of files and directories in the given path.
    """
    return [Path(p) for p in await _listdir(str(path))]


@command
async def _mkdir(path: str, *, exists_ok: bool) -> None: ...


async def mkdir(path: Path, *, exists_ok: bool = False) -> None:
    """Create a directory at the given path.

    :param path: The path to the directory to create.
    :param exists_ok: If True, do not raise an error if the directory already
    exists.
    """
    await _mkdir(str(path), exists_ok=exists_ok)


@command
async def _remove(path: str, *, missing_ok: bool) -> None: ...


async def remove(path: Path, *, missing_ok: bool = False) -> None:
    """Remove the file or directory at the given path. If the path is a directory,
    remove it recursively.

    :param path: The path to the file or directory to remove.
    :param missing_ok: If True, do not raise an error if the file or directory
    does not exist.
    """
    await _remove(str(path), missing_ok=missing_ok)
