pub mod dtwain;
pub mod twain;
pub mod wia;

use image::ImageFormat;

use crate::image::{convert, dib_to_bmp};

use crate::scanner::twain::Twain;
use crate::utils::to_base64;

use anyhow::Result;

#[derive(serde::Serialize, serde::Deserialize)]
#[serde(rename_all = "camelCase")]
enum ScannerAPI {
    Twain,
    Wia,
}

#[derive(serde::Serialize, serde::Deserialize)]
pub struct Scanner {
    name: String,
    api: ScannerAPI,
}

pub trait Scannable {
    /// Gets the names of all available scanners.
    ///
    /// # Errors
    ///
    /// Returns an error if the scanner names cannot be retrieved.
    fn get_scanner_names(&self) -> Result<Vec<String>>;

    /// Acquires DIB images from the given scanner.
    ///
    /// If the acquisition is cancelled, an empty vector is returned. If the acquisition fails,
    /// an error is returned with the last error code.
    ///
    /// # Errors
    ///
    /// Returns an error if the acquisition fails, or if the images cannot be retrieved.
    fn acquire_images(&self, scanner: &Scanner) -> Result<Vec<Vec<u8>>>;
}

#[tauri::command]
pub fn scanner_list() -> Result<Vec<Scanner>, String> {
    let twain = Twain::new().map_err(|e| e.to_string())?;

    let names = twain.get_scanner_names().map_err(|e| e.to_string())?;

    Ok(names
        .into_iter()
        .map(|name| Scanner {
            name,
            api: ScannerAPI::Twain,
        })
        .collect())
}

#[tauri::command]
pub fn scanner_scan(scanner: Scanner) -> Result<Vec<String>, String> {
    let images = match scanner.api {
        ScannerAPI::Twain => {
            let twain = Twain::new().unwrap();

            twain.acquire_images(&scanner).unwrap()
        }
        _ => return Err("Unsupported protocol".to_string()),
    };

    let images: Result<Vec<String>> = images
        .iter()
        .enumerate()
        .map(|(i, image)| {
            let image = dib_to_bmp(image)?;
            let image = convert(&image, ImageFormat::Bmp, ImageFormat::Jpeg)?;
            std::fs::write(format!("test_{i}.jpg"), &image)?;
            Ok(to_base64(&image))
        })
        .collect();

    images.map_err(|e| e.to_string())
}
