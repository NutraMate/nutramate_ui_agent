"""Module for scanning documents from a scanner."""

import logging
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import override

import pythoncom
from win32com.client import Dispatch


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
        path = Path("temp.jpg")
        path.unlink(missing_ok=True)

        self.save(path)
        data = path.read_bytes()
        path.unlink(missing_ok=True)
        return data

    def save(self, path: Path) -> None:
        """Save the document to the specified path.

        :param path: The path to save the document to.
        """
        self.logger.info("Saving document to %s", path)
        self._save_func(str(path))


class Scanner(ABC):
    """Abstract class representing a scanner."""

    @abstractmethod
    def scan_documents(self) -> list[Document]:
        """Scan documents from the scanner.

        :returns: A list of scanned documents.
        """


class TwainScanner(Scanner):
    """Scanner class that uses the TWAIN interface for scanning documents."""

    @override
    def __init__(self) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)

    @override
    def scan_documents(self) -> list[Document]:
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
    def scan_documents(self) -> list[Document]:
        documents: list[Document] = []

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

                documents.append(Document(image.SaveFile))
        finally:
            pythoncom.CoUninitialize()  # Cleanup COM

        return documents


class AutoScanner(Scanner):
    """Automatically detects the available scanner interface (WIA or TWAIN) and
    performs scanning.
    """

    @override
    def __init__(self) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
        self.scanner = self._get_scanner()

    def _get_scanner(self) -> Scanner:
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
    def scan_documents(self) -> list[Document]:
        return self.scanner.scan_documents()


def scan() -> Iterable[Document]:
    """Scan documents."""
    return AutoScanner().scan_documents()


if __name__ == "__main__":
    logger = logging.getLogger(__name__)

    scanner = AutoScanner()  # Initialize scanner
    scanned = scanner.scan_documents()  # Start scanning

    for i, doc in enumerate(scanned):
        logger.info("Scanned document: %s", doc)
        doc.save(Path(f"scanned_{i}.jpg"))
