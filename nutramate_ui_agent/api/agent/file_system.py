"""File system API."""

import base64
from typing import TYPE_CHECKING, override

from solara import Path

from nutramate_ui_agent.api.agent.command import CommandGroup, command

if TYPE_CHECKING:
    from nutramate_ui_agent.api.agent import Agent


__all__ = ["FileSystem"]


class FileSystem(CommandGroup):
    """File system commands."""

    @override
    def __init__(self, agent: "Agent") -> None:
        super().__init__()
        self._agent = agent

    @property
    @override
    def agent(self) -> "Agent":
        return self._agent

    @command
    async def _read_text(self, path: str) -> str:
        ...

    async def read_text(self, path: Path) -> str:
        """Read the contents of a text file.

        :param path: The path to the file to read.
        :returns: The contents of the file.
        """
        return await self._read_text(str(path))

    @command
    async def _read_bytes(self, path: str) -> str:
       ...

    async def read_bytes(self, path: Path) -> bytes:
        """Read the contents of a binary file.

        :param path: The path to the file to read.
        :returns: The contents of the file.
        """
        return base64.b64decode(await self._read_bytes(str(path)))

    @command
    async def _write_text(self, path: str, text: str) -> None:
        ...

    async def write_text(self, path: Path, text: str) -> None:
        """Write text to a file.

        :param path: The path to the file where the text will be written.
        :param text: The text content to write to the file.
        """
        await self._write_text(str(path), text)

    @command
    async def _write_bytes(self, path: str, data: str) -> None:
        ...

    async def write_bytes(self, path: Path, data: bytes) -> None:
        """Write binary data to a file.

        :param path: The path to the file where the data will be written.
        :param data: The binary data to write to the file.
        """
        await self._write_bytes(str(path), base64.b64encode(data).decode())

    @command
    async def _exists(self, path: str) -> bool:
        ...

    async def exists(self, path: Path) -> bool:
        """Check if the given path exists.

        :param path: The path to check.
        :returns: True if the path exists, False otherwise.
        """
        return await self._exists(str(path))

    @command
    async def _is_file(self, path: str) -> bool:
        ...

    async def is_file(self, path: Path) -> bool:
        """Check if the given path is a file.

        :param path: The path to check.
        :returns: True if the path is a file, False otherwise.
        """
        return await self._is_file(str(path))

    async def is_dir(self, path: Path) -> bool:
        """Check if the given path is a directory.

        :param path: The path to check.
        :returns: True if the path is a directory, False otherwise.
        """
        return not await self.is_file(path)

    @command
    async def _listdir(self, path: str) -> list[str]:
        ...

    async def listdir(self, path: Path) -> list[Path]:
        """Return a list of files and directories in the given path.

        :param path: The path to list the contents of.
        :returns: A list of files and directories in the given path.
        """
        return [Path(p) for p in await self._listdir(str(path))]

    @command
    async def _mkdir(self, path: str, *, exists_ok: bool) -> None:
        ...

    async def mkdir(self, path: Path, *, exists_ok: bool = False) -> None:
        """Create a directory at the given path.

        :param path: The path to the directory to create.
        :param exists_ok: If True, do not raise an error if the directory already
        exists.
        """
        await self._mkdir(str(path), exists_ok=exists_ok)

    @command
    async def _remove(self, path: str, *, missing_ok: bool) -> None:
        ...

    async def remove(self, path: Path, *, missing_ok: bool = False) -> None:
        """Remove the file or directory at the given path. If the path is a directory,
        remove it recursively.

        :param path: The path to the file or directory to remove.
        :param missing_ok: If True, do not raise an error if the file or directory
        does not exist.
        """
        await self._remove(str(path), missing_ok=missing_ok)
