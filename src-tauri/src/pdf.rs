use anyhow::{anyhow, Result};
use base64::Engine;
use image::codecs::jpeg::JpegEncoder;
use image::{ExtendedColorType, ImageEncoder};
use pdfium_render::prelude::*;
use std::collections::HashSet;
use tauri::ipc::Response;
use tauri::path::BaseDirectory;
use tauri::{AppHandle, Manager};

fn get_pdfium(app_handle: &AppHandle) -> Result<Pdfium> {
    let resource_path = app_handle
        .path()
        .resolve("resources", BaseDirectory::Resource)?
        .join("pdfium.dll");

    if !resource_path.exists() {
        return Err(anyhow!(
            "pdfium.dll not found at: {}",
            resource_path.display()
        ));
    }

    Ok(Pdfium::new(Pdfium::bind_to_library(resource_path)?))
}

/// Returns the number of pages in the given PDF document.
#[tauri::command]
pub fn pdf_num_pages(app_handle: AppHandle, pdf: Vec<u8>) -> Result<u32, String> {
    let pdfium = get_pdfium(&app_handle).map_err(|e| e.to_string())?;

    let document = pdfium
        .load_pdf_from_byte_slice(&pdf, None)
        .map_err(|e| format!("Failed to load PDF: {}", e))?;

    Ok(document.pages().len() as u32)
}

/// Generates thumbnails for the given PDF document, with each thumbnail
/// rendered at 612x792 pixels, and encoded as a JPEG image. The
/// thumbnails are returned as a vector of base64-encoded strings.
///
/// # Errors
///
/// Returns an error if the PDF document cannot be loaded, or if any
/// page fails to render or encode as a JPEG image.
#[tauri::command]
pub fn pdf_thumbnails(app_handle: AppHandle, pdf: Vec<u8>) -> Result<Vec<String>, String> {
    let pdfium = get_pdfium(&app_handle).map_err(|e| e.to_string())?;

    let document = pdfium
        .load_pdf_from_byte_slice(&pdf, None)
        .map_err(|e| format!("Failed to load PDF: {}", e))?;

    let render_config = PdfRenderConfig::new()
        .set_target_width(612)
        .set_target_height(792);

    let thumbnails = document
        .pages()
        .iter()
        .map(|page| {
            let rgb_image = page
                .render_with_config(&render_config)
                .map_err(|e| format!("Failed to render page: {}", e))?
                .as_image()
                .into_rgb8();

            let mut buf = Vec::new();
            {
                let encoder = JpegEncoder::new(&mut buf);
                encoder
                    .write_image(
                        &rgb_image,
                        rgb_image.width(),
                        rgb_image.height(),
                        ExtendedColorType::Rgb8,
                    )
                    .map_err(|e| format!("Failed to encode rendered image as JPEG: {}", e))?;
            }

            Ok(base64::engine::general_purpose::STANDARD.encode(&buf))
        })
        .collect::<Result<Vec<String>, String>>()?;

    Ok(thumbnails)
}

/// Deletes the specified pages from the PDF document and returns the modified PDF document in bytes.
#[tauri::command]
pub fn pdf_delete_pages(
    app_handle: AppHandle,
    pdf: Vec<u8>,
    indexes: Vec<u32>,
) -> Result<Response, String> {
    let pdfium = get_pdfium(&app_handle).map_err(|e| e.to_string())?;

    let document = pdfium
        .load_pdf_from_byte_slice(&pdf, None)
        .map_err(|e| format!("Failed to load PDF: {}", e))?;

    let mut indexes: Vec<u32> = HashSet::<u32>::from_iter(indexes).into_iter().collect();
    indexes.sort_by(|a, b| b.cmp(a));

    for index in indexes {
        let page_count = document.pages().len() as u32;

        if index >= page_count {
            return Err(format!(
                "Page index {} is out of bounds (page count: {})",
                index, page_count
            ));
        }

        document
            .pages()
            .get(index as u16)
            .map_err(|e| format!("Failed to get page at index {}: {}", index, e))?
            .delete()
            .map_err(|e| format!("Failed to delete page at index {}: {}", index, e))?;
    }

    let output = document
        .save_to_bytes()
        .map_err(|e| format!("Failed to save modified PDF: {}", e))?;

    Ok(Response::new(output))
}
