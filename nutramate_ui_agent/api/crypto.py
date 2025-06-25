"""Crypto API."""

from datetime import timedelta
from pathlib import Path
from typing import overload
from uuid import uuid4

import httpx

from nutramate_ui_agent.api import BASE_URL
from nutramate_ui_agent.utils import is_encrypting, is_pytesting

__all__ = [
    "decrypt",
    "encrypt",
    "from_encrypted_file_name",
    "from_encrypted_path",
    "read_bytes",
    "read_text",
    "to_encrypted_file_name",
    "to_encrypted_path",
    "write_bytes",
    "write_text",
]

URL = BASE_URL / "crypto"
SUFFIX = ".enc"
TIMEOUT = timedelta(seconds=60)


def _is_testing() -> bool:
    return is_pytesting()


def _get_file_name() -> str:
    return f"{uuid4().hex}.bin"


def to_encrypted_file_name(name: str) -> str:
    """Return a new file name with an encryption-specific suffix appended to the
    filename.

    If the file name already has the suffix, return the original file name.

    :param name: The file name to encrypt
    :return: The encrypted file name
    """
    if name.endswith(SUFFIX) or _is_testing():
        return name

    return name + SUFFIX


def from_encrypted_file_name(name: str) -> str:
    """Revert a file name modified by `to_encrypted_file_name` by removing the
    encryption-specific suffix. If the file name does not have the suffix,
    return the original file name.

    :param name: The file name with the encryption suffix.
    :return: The original file name with the suffix removed.
    """
    if _is_testing():
        return name

    return name.removesuffix(SUFFIX)


def to_encrypted_path(path: Path) -> Path:
    """Return a new path with an encryption-specific suffix appended to the filename.
    If the file already has the suffix, return the original path.

    This is typically used to indicate that the file has been encrypted,
    without altering the original file's directory or extension.

    :param path: The original file path.
    :return: A new path with the encryption suffix added.
    """
    if _is_testing() or not is_encrypting():
        return path

    return path.with_name(to_encrypted_file_name(path.name))


def from_encrypted_path(path: Path) -> Path:
    """Revert a path modified by `to_encrypted_path` by removing the
    encryption-specific suffix. If the file does not have the suffix,
    return the original path.

    :param path: The path with the encryption suffix.
    :return: The original file path with the suffix removed.
    """
    if _is_testing() or not is_encrypting():
        return path

    return path.with_name(from_encrypted_file_name(path.name))


@overload
def encrypt(data: str) -> bytes: ...


@overload
def encrypt(data: bytes) -> bytes: ...


@overload
def encrypt(data: Path) -> bytes: ...


def encrypt(data: str | bytes | Path) -> bytes:
    """Encrypt the provided data by sending it to a remote service.

    :param data: The data to encrypt, which can be a string, bytes, or a file path.
    :param name: The name of the file being uploaded, used as metadata.
    :return: The encrypted data as bytes.
    :raises httpx.HTTPStatusError: If the HTTP request to the encryption service fails.
    """
    if isinstance(data, str):
        data = data.encode()
    elif isinstance(data, Path):
        data = to_encrypted_path(data).read_bytes()

    if _is_testing() or not is_encrypting():
        return data

    response = httpx.post(
        str(URL / "encrypt/"),
        files={"file": (_get_file_name(), data, "application/octet-stream")},
        timeout=TIMEOUT.total_seconds(),
    )
    response.raise_for_status()
    return response.content


@overload
def decrypt(data: bytes) -> bytes: ...


@overload
def decrypt(data: Path) -> bytes: ...


def decrypt(data: bytes | Path) -> bytes:
    """Decrypt the provided data by sending it to a remote service.

    :param data: The data to decrypt, which can be bytes or a file path.
    :return: The decrypted data as bytes.
    :raises httpx.HTTPStatusError: If the HTTP request to the decryption service fails.
    """
    if isinstance(data, Path):
        data = to_encrypted_path(data).read_bytes()

    if _is_testing() or not is_encrypting():
        return data

    response = httpx.post(
        str(URL / "decrypt/"),
        files={"file": (_get_file_name(), data, "application/octet-stream")},
        timeout=TIMEOUT.total_seconds(),
    )
    response.raise_for_status()

    return response.content


def is_encrypted(path: Path) -> bool:
    return path.name.endswith(SUFFIX)


def write_text(path: Path, data: str) -> None:
    """Write a string to a file, encrypting it before writing.

    This is a convenience function that encrypts the data before writing it to
    the file. The file is saved with an encryption-specific suffix to indicate
    that it has been encrypted.

    :param path: The path to the file to write
    :param data: The data to write to the file
    """
    to_encrypted_path(path).write_bytes(encrypt(data))


def write_bytes(path: Path, data: bytes) -> None:
    """Write bytes to a file, encrypting them before writing.

    This is a convenience function that encrypts the data before writing it to
    the file. The file is saved with an encryption-specific suffix to indicate
    that it has been encrypted.

    :param path: The path to the file to write
    :param data: The data to write to the file
    """
    to_encrypted_path(path).write_bytes(encrypt(data))


def read_text(path: Path) -> str:
    """Read text from a file, decrypting it first.

    This is a convenience function that decrypts the data before returning it.
    The file is expected to have an encryption-specific suffix to indicate that
    it has been encrypted.

    :param path: The path to the file to read
    :return: The decrypted text
    """
    return decrypt(path).decode()


def read_bytes(path: Path) -> bytes:
    """Read bytes from a file, decrypting them first.

    This is a convenience function that decrypts the data before returning it.
    The file is expected to have an encryption-specific suffix to indicate that
    it has been encrypted.

    :param path: The path to the file to read
    :return: The decrypted data
    """
    return decrypt(path)
