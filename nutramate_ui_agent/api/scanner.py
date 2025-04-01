"""Module for scanning documents from a scanner."""

import logging
import secrets
import shutil
import tempfile
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import override

from nutramate_ui_agent.utils import is_testing, platform
from nutramate_ui_agent.utils.constants import APP_DIR
from nutramate_ui_agent.utils.platform import OperatingSystem, OSNotSupportedError

__all__ = [
    "Document",
    "ScannerNotFoundError",
    "scan",
]

_MOCK_DOCUMENT_PATH = APP_DIR / "assets" / "logo.jpg"


class ScannerNotFoundError(Exception):
    """Exception raised when no compatible scanner is found."""


class Document:
    """Class representing a scanned document."""

    @override
    def __init__(self, save_func: Callable[[str], None]) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
        self._save_func = save_func

    def data(self) -> bytes:
        """Get the data of the document."""
        with tempfile.NamedTemporaryFile() as f:
            self.save(Path(f.name))
            f.seek(0)
            return f.read()

    def save(self, path: Path) -> None:
        """Save the document to the specified path.

        :param path: The path to save the document to.
        """
        self.logger.info("Saving scanned document to %s", path)
        self._save_func(str(path))


class MockDocument(Document):
    """Mock class representing a scanned document."""

    @override
    def __init__(self) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)

    @override
    def data(self) -> bytes:
        return _MOCK_DOCUMENT_PATH.read_bytes()

    @override
    def save(self, path: Path) -> None:
        self.logger.info("Saving mock scanned document to %s", path)
        shutil.copyfile(_MOCK_DOCUMENT_PATH, path)


class Scanner(ABC):
    """Abstract class representing a scanner."""

    @abstractmethod
    def scan(self) -> Iterable[Document]:
        """Scan documents from the scanner.

        :returns: An iterable of scanned documents.
        """


class TwainScanner(Scanner):
    """Scanner class that uses the TWAIN interface for scanning documents."""

    @override
    def __init__(self) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)

    @override
    def scan(self) -> Iterable[Document]:
        import pytwain

        self.logger.info("Initializing pytwain...")
        app_id = pytwain.ApplicationId(
            product_name="AutoScanner"
        )  # Create TWAIN application ID
        manager = pytwain.SourceManager(app_id)  # Get TWAIN source manager
        sources = manager.get_sources()  # Get available TWAIN sources

        if not sources:
            raise ScannerNotFoundError("No TWAIN-compatible devices found.") from None

        source = sources[0]  # Use the first available source
        self.logger.info("Selected TWAIN source: %s", source.name)
        source.open()  # Open scanner source

        try:
            images = source.acquire()  # Acquire images from scanner
        finally:
            source.close()  # Always close the source after scan

        return [Document(img.save) for img in images]


class WiaScanner(Scanner):
    """Scanner class that uses the WIA interface for scanning documents."""

    @override
    def __init__(self) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)

    @override
    def scan(self) -> Iterable[Document]:
        import pythoncom
        from win32com.client import Dispatch

        pythoncom.CoInitialize()  # Required for COM operations on Windows

        try:
            wia = Dispatch("WIA.CommonDialog")  # Create WIA dialog
            device = wia.ShowSelectDevice()  # Prompt user to select scanner

            if device is None:
                raise ScannerNotFoundError("No WIA-compatible devices found.") from None

            self.logger.info(
                "Device Selected: %s", str(device.Properties["Name"].Value)
            )
            self.logger.info("Starting WIA scan. Press Ctrl+C to interrupt.\n")

            while True:
                try:
                    image = wia.ShowTransfer(device.Items[1])  # Transfer scanned image
                except Exception as e:
                    if "no documents left" in str(e).lower():
                        break
                    raise

                if not image:
                    raise RuntimeError("Scan failed or canceled.") from None

                yield Document(image.SaveFile)
        finally:
            pythoncom.CoUninitialize()  # Cleanup COM


class AutoScanner(Scanner):
    """Automatically detects the available scanner interface (WIA or TWAIN) and
    performs scanning.
    """

    @override
    def __init__(self) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
        self._scanner = self._get_scanner()

    def _get_scanner(self) -> Scanner:
        import pythoncom
        from win32com.client import Dispatch

        pythoncom.CoInitialize()  # Start COM for WIA
        wia = Dispatch("WIA.CommonDialog")  # Attempt to use WIA
        device = wia.ShowSelectDevice()  # Show device selector
        pythoncom.CoUninitialize()  # Cleanup COM
        if device is not None:
            self.logger.info("WIA-compatible scanner detected.")
            return WiaScanner()

        try:
            import pytwain
        except ImportError:
            pass
        else:
            app_id = pytwain.ApplicationId(product_name="AutoScanner")
            manager = pytwain.SourceManager(app_id)
            sources = manager.get_sources()
            if sources:
                self.logger.info("TWAIN-compatible scanner detected.")
                return TwainScanner()

        raise ScannerNotFoundError("No compatible scanner found.")

    @override
    def scan(self) -> Iterable[Document]:
        return self._scanner.scan()


def scan() -> Iterable[Document]:
    """Scan documents from the connected scanner.

    :returns: An iterable of scanned documents
    """
    if is_testing():
        num_documents = secrets.randbelow(5) + 1
        for _ in range(num_documents):
            time.sleep(1)
            yield MockDocument()

        return

    if platform.get() != OperatingSystem.WINDOWS:
        raise OSNotSupportedError("scan() is only supported on Windows.")

    yield from AutoScanner().scan()
