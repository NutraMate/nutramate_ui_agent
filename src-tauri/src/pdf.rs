use anyhow::{anyhow, Result};
use pdfium_render::prelude::*;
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

    for index in indexes {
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
