"""Crypto API."""

from pathlib import Path
from typing import overload
from uuid import uuid4

import httpx

from nutramate_ui_agent.api import BASE_URL

__all__ = [
    "decrypt",
    "encrypt",
    "from_encrypted_path",
    "to_encrypted_path",
]

URL = BASE_URL / "crypto"
SUFFIX = ".enc"


def _get_file_name() -> str:
    return f"{uuid4().hex}.bin"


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
        data = data.read_bytes()

    response = httpx.post(
        str(URL / "encrypt/"),
        files={"file": (_get_file_name(), data, "application/octet-stream")},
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
        data = data.read_bytes()

    response = httpx.post(
        str(URL / "decrypt/"),
        files={"file": (_get_file_name(), data, "application/octet-stream")},
    )
    response.raise_for_status()

    return response.content


def to_encrypted_path(path: Path) -> Path:
    """Return a new path with an encryption-specific suffix appended to the filename.

    This is typically used to indicate that the file has been encrypted,
    without altering the original file's directory or extension.

    :param path: The original file path.
    :return: A new path with the encryption suffix added.
    """
    return path.with_name(path.name + SUFFIX)


def from_encrypted_path(path: Path) -> Path:
    """Revert a path modified by `to_encrypted_path` by removing the
    encryption-specific suffix.

    :param path: The path with the encryption suffix.
    :return: The original file path with the suffix removed.
    :raises ValueError: If the path does not have the expected suffix.
    """
    if not path.name.endswith(SUFFIX):
        raise ValueError(f"Path {path} does not end with '{SUFFIX}'")

    return path.with_name(path.name[: -len(SUFFIX)])
