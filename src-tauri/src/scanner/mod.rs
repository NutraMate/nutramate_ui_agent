pub mod dtwain;
pub mod twain;
pub mod wia;

use image::ImageFormat;

use crate::image::{convert, dib_to_bmp};

use crate::scanner::twain::Twain;
use crate::scanner::wia::Wia;
use crate::utils::to_base64;

use anyhow::Result;

#[derive(Debug, serde::Serialize, serde::Deserialize)]
#[serde(rename_all = "camelCase")]
enum ScannerAPI {
    Twain,
    Wia,
}

#[derive(Debug, serde::Serialize, serde::Deserialize)]
pub struct Scanner {
    id: String,
    name: String,
    api: ScannerAPI,
}

pub trait Scannable {
    /// Returns a list of available scanners.
    fn get_scanners(&self) -> Result<Vec<Scanner>>;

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
    let wia = Wia::new().map_err(|e| e.to_string())?;
    wia.get_scanners().map_err(|e| e.to_string())

    // let twain = Twain::new().map_err(|e| e.to_string())?;
    // twain.get_scanners().map_err(|e| e.to_string())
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
