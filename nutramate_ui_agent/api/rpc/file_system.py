"""File system API."""

import base64
import shutil
from datetime import datetime

from solara import Path

from nutramate_ui_agent.api.rpc.command import command
from nutramate_ui_agent.utils.constants import ROOT_DIR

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


@command()
def _root_dir() -> str:
    return str(ROOT_DIR)


def root_dir() -> Path:
    """Get the root directory of the file system.

    :returns: The root directory of the file system.
    """
    return Path(_root_dir())


@command()
def _read_text(path: str) -> str:
    return Path(path).read_text()


def read_text(path: Path) -> str:
    """Read the contents of a text file.

    :param path: The path to the file to read.
    :returns: The contents of the file.
    """
    return _read_text(str(path))


@command()
def _read_bytes(path: str) -> str:
    return base64.b64encode(Path(path).read_bytes()).decode()


def read_bytes(path: Path) -> bytes:
    """Read the contents of a binary file.

    :param path: The path to the file to read.
    :returns: The contents of the file.
    """
    return base64.b64decode(_read_bytes(str(path)))


@command()
def _write_text(path: str, text: str) -> None:
    Path(path).write_text(text)


def write_text(path: Path, text: str) -> None:
    """Write text to a file.

    :param path: The path to the file where the text will be written.
    :param text: The text content to write to the file.
    """
    _write_text(str(path), text)


@command()
def _write_bytes(path: str, data: str) -> None:
    Path(path).write_bytes(base64.b64decode(data))


def write_bytes(path: Path, data: bytes) -> None:
    """Write binary data to a file.

    :param path: The path to the file where the data will be written.
    :param data: The binary data to write to the file.
    """
    _write_bytes(str(path), base64.b64encode(data).decode())


@command()
def _exists(path: str) -> bool:
    return Path(path).exists()


def exists(path: Path) -> bool:
    """Check if the given path exists.

    :param path: The path to check.
    :returns: True if the path exists, False otherwise.
    """
    return _exists(str(path))


@command()
def _is_file(path: str) -> bool:
    return Path(path).is_file()


def is_file(path: Path) -> bool:
    """Check if the given path is a file.

    :param path: The path to check.
    :returns: True if the path is a file, False otherwise.
    """
    return _is_file(str(path))


def is_dir(path: Path) -> bool:
    """Check if the given path is a directory.

    :param path: The path to check.
    :returns: True if the path is a directory, False otherwise.
    """
    return not is_file(path)


@command()
def _listdir(path: str) -> list[str]:
    return [str(p) for p in Path(path).iterdir()]


def listdir(path: Path) -> list[Path]:
    """Return a list of files and directories in the given path.

    :param path: The path to list the contents of.
    :returns: A list of files and directories in the given path.
    """
    return [Path(p) for p in _listdir(str(path))]


@command()
def _mkdir(path: str, *, parents: bool, exist_ok: bool) -> None:
    Path(path).mkdir(parents=parents, exist_ok=exist_ok)


def mkdir(path: Path, *, parents: bool = True, exist_ok: bool = False) -> None:
    """Create a directory at the given path.

    :param path: The path to the directory to create.
    :param parents: If True, create parent directories if they do not exist.
    :param exist_ok: If True, do not raise an error if the directory already
    exists.
    """
    _mkdir(str(path), parents=parents, exist_ok=exist_ok)


@command()
def _remove(path: str, *, missing_ok: bool) -> None:
    path_obj = Path(path)
    if path_obj.is_dir():
        shutil.rmtree(path, ignore_errors=missing_ok)
        return

    path_obj.unlink(missing_ok=missing_ok)


def remove(path: Path, *, missing_ok: bool = False) -> None:
    """Remove the file or directory at the given path. If the path is a directory,
    remove it recursively.

    :param path: The path to the file or directory to remove.
    :param missing_ok: If True, do not raise an error if the file or directory
    does not exist.
    """
    _remove(str(path), missing_ok=missing_ok)


@command()
def _time_updated(path: str) -> str:
    return datetime.fromtimestamp(Path(path).stat().st_mtime).astimezone().isoformat()


def time_updated(path: Path) -> datetime:
    """Get the last modified time of the file at the given path.

    :param path: The path to the file to get the last modified time of.
    :returns: The last modified time of the file at the given path.
    """
    return datetime.fromisoformat(_time_updated(str(path)))


@command()
def _time_created(path: str) -> str:
    return (
        datetime.fromtimestamp(Path(path).stat().st_birthtime).astimezone().isoformat()
    )


def time_created(path: Path) -> datetime:
    """Get the creation time of the file at the given path.

    :param path: The path to the file to get the creation time of.
    :returns: The creation time of the file at the given path.
    """
    return datetime.fromisoformat(_time_created(str(path)))


@command()
def _is_empty(path: str) -> bool:
    return not Path(path).glob("*")


def is_empty(path: Path) -> bool:
    """Check if the given path is empty.

    :param path: The path to check.
    :returns: True if the path is empty, False otherwise.
    """
    return _is_empty(str(path))


@command()
def _copy(src: str, dst: str, *, exist_ok: bool) -> None:
    shutil.copytree(src, dst, dirs_exist_ok=exist_ok)


def copy(src: Path, dst: Path, *, exist_ok: bool = False) -> None:
    """Copy the file or directory at the source path to the destination path.

    :param src: The source path to copy from.
    :param dst: The destination path to copy to.
    :param exist_ok: If True, overwrite it if the destination file or
    directory already exists.
    """
    _copy(str(src), str(dst), exist_ok=exist_ok)


@command()
def _size(path: str) -> int:
    return Path(path).stat().st_size


def size(path: Path) -> int:
    """Get the size of the file or directory at the given path in bytes.

    :param path: The path to the file or directory to get the size of.
    :returns: The size of the file or directory at the given path.
    """
    return _size(str(path))
