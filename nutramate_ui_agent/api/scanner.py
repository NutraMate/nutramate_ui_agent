"""Module for scanning documents from a scanner."""

import logging
import secrets
import shutil
import tempfile
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable
from enum import IntEnum
from io import BytesIO
from pathlib import Path
from typing import NoReturn, cast, override

from PIL import Image

from nutramate_ui_agent.utils import is_pytesting, operating_system
from nutramate_ui_agent.utils.constants import APP_DIR
from nutramate_ui_agent.utils.operating_system import (
    OperatingSystem,
    OSNotSupportedError,
)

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


class NoPaperError(ScannerError):
    """Exception raised when there is no paper in the scanner."""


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
        super().__init__()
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
        super().__init__()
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

    @abstractmethod
    def is_available(self) -> bool:
        """Check if the scanner is available."""


class TwainScanner(Scanner):
    """Scanner class that uses the TWAIN interface for scanning documents."""

    @override
    def __init__(self) -> None:
        super().__init__()
        self.logger = logging.getLogger(self.__class__.__name__)

    @override
    def scan(self) -> Iterable[Document]:
        import twain

        def has_paper(src: twain.Source) -> bool:
            return cast("bool", src.get_capability_current(twain.CAP_FEEDERLOADED)[1])

        def set_num_scans(src: twain.Source, num: int) -> None:
            """Set how many papers to scan at once."""
            src.set_capability(twain.CAP_XFERCOUNT, twain.TWTY_INT16, num)

        while True:
            with twain.SourceManager() as sm:
                src_names = sm.source_list
                if len(src_names) == 0:
                    raise ScannerNotFoundError("No compatible TWAIN scanner found.")

                try:
                    src = sm.open_source(src_names[0])
                except twain.exceptions.CheckDeviceOnlineError as e:
                    raise ScannerNotFoundError(
                        "No compatible TWAIN scanner found."
                    ) from e

                if src is None:
                    raise ScannerNotFoundError("No compatible TWAIN scanner found.")

                self.logger.info("Using TWAIN source: %s", src.name)

                set_num_scans(src, 1)

                if not has_paper(src):
                    self.logger.info("No more papers detected in the scanner.")
                    break

                src.request_acquire(show_ui=False, modal_ui=False)

                try:
                    handle, _ = src.xfer_image_natively()
                except twain.exceptions.DSTransferCancelled:
                    break

                # since path is not given to dib_to_bm_file(),
                # we know that the return type is bytes
                bmp_bytes = cast("bytes", twain.dib_to_bm_file(handle))

            img = Image.open(BytesIO(bmp_bytes), formats=["bmp"])

            yield DocumentImpl(img.save)
            time.sleep(1)

    @override
    def is_available(self) -> bool:
        import twain

        with twain.SourceManager() as sm:
            source_names = sm.source_list

            if len(source_names) == 0:
                return False

            try:
                sm.open_source(source_names[0])
            except (
                twain.exceptions.CheckDeviceOnlineError,
                twain.exceptions.SMLoadFileFailed,
            ):
                return False
            except Exception:
                self.logger.exception("Failed to open TWAIN source")
                return False

        return True


class WiaScanner(Scanner):
    """Scanner class that uses the WIA interface for scanning documents."""

    class ErrorCode(IntEnum):
        """Error codes returned by the WIA interface."""

        SCANNER_NOT_AVAILABLE = -2145320939
        NO_DOCUMENTS_LEFT = -2145320957
        PAPER_JAMMED = -2145320958

    @override
    def __init__(self) -> None:
        super().__init__()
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

            while True:
                try:
                    # Their indexing starts with 1. Why???
                    image = wia.ShowTransfer(device.Items[1])
                except pywintypes.com_error as e:
                    try:
                        self._raise(e)
                    except NoPaperError:
                        break
                else:
                    yield DocumentImpl(image.SaveFile)
                    time.sleep(1)
        finally:
            pythoncom.CoUninitialize()  # Cleanup COM

    @override
    def is_available(self) -> bool:
        import pythoncom
        from win32com.client import Dispatch

        pythoncom.CoInitialize()  # Start COM for WIA
        wia = Dispatch("WIA.CommonDialog")  # Attempt to use WIA
        try:
            device = wia.ShowSelectDevice()  # Show device selector
        except pythoncom.com_error as e:
            try:
                self._raise(e)
            except ScannerNotFoundError:
                return False
            except Exception:
                self.logger.exception("Failed to open WIA source")
                return False
        finally:
            pythoncom.CoUninitialize()

        return device is not None

    def _raise(self, e: Exception) -> NoReturn:
        _, description, details, _ = e.args

        if details is None:
            raise ScannerError(description) from e

        _, _, description, *_, error_code = details

        match error_code:
            case self.ErrorCode.SCANNER_NOT_AVAILABLE:
                raise ScannerNotFoundError(description) from e
            case self.ErrorCode.NO_DOCUMENTS_LEFT:
                raise NoPaperError(description) from e
            case self.ErrorCode.PAPER_JAMMED:
                raise PaperJammedError(description) from e
            case _:
                raise ScannerError(f"{error_code}: {description}") from e


def scan() -> Iterable[Document]:
    """Scan documents from the connected scanner.

    :returns: An iterable of scanned documents
    :raises ScannerNotFoundError: If no compatible scanner is found
    """
    if is_pytesting():
        num_documents = secrets.randbelow(5) + 1
        for _ in range(num_documents):
            time.sleep(1)
            yield MockDocument()

        return

    if operating_system.get_operating_system() != OperatingSystem.WINDOWS:
        raise OSNotSupportedError("scan() is only supported on Windows.")

    for scanner_class in [TwainScanner, WiaScanner]:
        scanner: Scanner = scanner_class()
        if scanner.is_available():
            yield from scanner.scan()
            return

    raise ScannerNotFoundError("No compatible scanner found.")
