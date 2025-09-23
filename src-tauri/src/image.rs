use byteorder::{LittleEndian, WriteBytesExt};
use image::{ImageFormat, ImageReader};
use std::io::Cursor;

use anyhow::Result;

/// Converts a Device-Independent Bitmap (DIB) to a BMP image.
///
/// This function takes a DIB as input, and returns a BMP image as output.
/// The output BMP image contains the same pixel data as the input DIB.
///
/// The function first constructs a BITMAPFILEHEADER, and then appends the DIB
/// to the header. The resulting BMP image is then returned.
///
/// # Errors
///
/// If the input DIB is invalid, or if there is an error during the conversion,
/// an error is returned.
pub fn dib_to_bmp(dib: &[u8]) -> Result<Vec<u8>> {
    let bitmap_file_header_size = 14;
    let bitmap_info_header_size = 40;

    let mut bmp = Vec::with_capacity(dib.len() + bitmap_file_header_size);

    let file_size = bitmap_file_header_size + dib.len();
    let pixel_offset = bitmap_file_header_size + bitmap_info_header_size;

    // Prepend Bitmap file header. See https://en.wikipedia.org/wiki/BMP_file_format#Bitmap_file_header
    bmp.extend_from_slice(b"BM"); // Signature
    bmp.write_u32::<LittleEndian>(file_size as u32)?; // File size
    bmp.write_u16::<LittleEndian>(0)?; // Reserved1
    bmp.write_u16::<LittleEndian>(0)?; // Reserved2
    bmp.write_u32::<LittleEndian>(pixel_offset as u32)?; // Offset to pixel data

    // Append the DIB which already contains BITMAPINFOHEADER + pixels
    bmp.extend_from_slice(dib);

    Ok(bmp)
}

/// Converts an image from one format to another.
///
/// If `from` is `None`, the format of the image is guessed.
///
/// # Errors
///
/// Returns an error if the image cannot be decoded or if there is an error
/// during the conversion.
pub fn convert_image(image: &[u8], from: Option<ImageFormat>, to: ImageFormat) -> Result<Vec<u8>> {
    let cursor = Cursor::new(image);
    let mut reader = ImageReader::new(cursor);

    if let Some(format) = from {
        reader.set_format(format);
    } else {
        reader = reader.with_guessed_format()?;
    }

    let img = reader.decode()?;

    let mut output = vec![];
    let mut writer = Cursor::new(&mut output);

    img.write_to(&mut writer, to)?;

    Ok(output)
}
