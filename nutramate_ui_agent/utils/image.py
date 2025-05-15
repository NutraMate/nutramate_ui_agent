"""Utility functions for working with images."""

import io

from PIL import Image, ImageFile

ImageFile.LOAD_TRUNCATED_IMAGES = True


def is_pdf(data: bytes) -> bool:
    """Check if the data is a PDF file.

    :param data: Data to check
    :return: True if the data is a PDF file, False otherwise
    """
    return data.startswith(b"%PDF")


def image2pdf(data: bytes) -> bytes:
    """Convert image data to PDF data. If the data is already a PDF data,
    return it as is.

    :param data: Image data in bytes
    :return: PDF data in bytes
    """
    if is_pdf(data):
        return data

    img = Image.open(io.BytesIO(data)).convert("RGB")

    buffer = io.BytesIO()
    img.save(buffer, format="PDF")
    return buffer.getvalue()
