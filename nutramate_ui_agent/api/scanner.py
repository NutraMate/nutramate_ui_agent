"""Module for scanning documents from a scanner."""

import logging
import secrets
import shutil
import tempfile
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable
from enum import Enum
from pathlib import Path
from typing import override

from nutramate_ui_agent.utils import is_testing, platform, to_ordinal
from nutramate_ui_agent.utils.constants import APP_DIR
from nutramate_ui_agent.utils.platform import OperatingSystem, OSNotSupportedError

__all__ = [
    "Document",
    "PaperJammedError",
    "ScannerError",
    "ScannerNotFoundError",
    "scan",
]

_MOCK_DOCUMENT_PATH = APP_DIR / "assets" / "logo.jpg"


class ScannerError(Exception):
    """Base class for scanner exceptions."""


class ScannerNotFoundError(ScannerError):
    """Exception raised when no compatible scanner is found."""


class PaperJammedError(ScannerError):
    """Exception raised when the paper in the scanner is jammed."""


class Document(ABC):
    """Abstract class representing a scanned document."""

    @abstractmethod
    def data(self) -> bytes:
        """Get the data of the document."""

    @abstractmethod
    def save(self, path: Path) -> None:
        """Save the document to the specified path.

        :param path: The path to save the document to.
        """


class DocumentImpl(Document):
    """Implementation of the Document interface."""

    @override
    def __init__(self, save_func: Callable[[str], None]) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
        self._save_func = save_func

    @override
    def data(self) -> bytes:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "temp.jpg"
            self.save(path)
            return path.read_bytes()

    @override
    def save(self, path: Path) -> None:
        self.logger.info("Saving document to %s", path)
        try:
            self._save_func(str(path))
        except Exception as e:
            raise ScannerError(f"Failed to save document to {path}") from e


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

        return [DocumentImpl(img.save) for img in images]


class WiaScanner(Scanner):
    """Scanner class that uses the WIA interface for scanning documents."""

    class ErrorCode(Enum):
        """Error codes returned by the WIA interface."""

        NO_DOCUMENTS_LEFT = -1  # This value is incorrect. Figure out the value and fix
        PAPER_JAMMED = -2145320958

    @override
    def __init__(self) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)

    @override
    def scan(self) -> Iterable[Document]:
        import pythoncom
        import pywintypes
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
            self.logger.info("Starting WIA scan.")

            count = 1
            while True:
                try:
                    # Their indexing starts with 1. Why???
                    image = wia.ShowTransfer(device.Items[1])
                except pywintypes.com_error as e:
                    _, description, details, _ = e.args

                    if details is None:
                        raise ScannerError(description) from e

                    _, _, description, *_, error_code = details

                    # Figure out the error code for no documents and place it
                    # inside match statement instead
                    if "no documents left" in description.lower():
                        break

                    match error_code:
                        case self.ErrorCode.PAPER_JAMMED:
                            raise PaperJammedError(
                                "Paper jammed while scanning "
                                f"{to_ordinal(count)} document."
                            ) from e

                    raise ScannerError(description) from e
                except Exception as e:
                    raise ScannerError(
                        f"Unknown error while scanning {to_ordinal(count)} document."
                    ) from e
                else:
                    yield DocumentImpl(image.SaveFile)
                    time.sleep(1)
                    count += 1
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
        scanner = self._get_wia_scanner() or self._get_twain_scanner()
        if scanner is None:
            raise ScannerNotFoundError("No compatible scanner found.")

        return scanner

    def _get_wia_scanner(self) -> WiaScanner | None:
        import pythoncom
        from win32com.client import Dispatch

        try:
            pythoncom.CoInitialize()  # Start COM for WIA
            wia = Dispatch("WIA.CommonDialog")  # Attempt to use WIA
            device = wia.ShowSelectDevice()  # Show device selector
            pythoncom.CoUninitialize()  # Cleanup COM
            if device is not None:
                self.logger.info("WIA-compatible scanner detected.")
                return WiaScanner()
        except Exception:
            self.logger.exception("Unexpected error while using WIA.")

        return None

    def _get_twain_scanner(self) -> TwainScanner | None:
        import pytwain

        try:
            app_id = pytwain.ApplicationId(product_name="AutoScanner")
            manager = pytwain.SourceManager(app_id)
            sources = manager.get_sources()
            if sources:
                self.logger.info("TWAIN-compatible scanner detected.")
                return TwainScanner()
        except Exception:
            self.logger.exception("Unexpected error while using TWAIN.")

        return None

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
