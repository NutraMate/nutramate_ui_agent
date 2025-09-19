pub mod dtwain;
pub mod twain;

use image::ImageFormat;

use crate::image::{convert, dib_to_bmp};

use crate::scanner::twain::Twain;
use crate::utils::to_base64;

use anyhow::Result;

#[derive(serde::Serialize, serde::Deserialize)]
#[serde(rename_all = "camelCase")]
enum ScannerProtocol {
    Twain,
    Wia,
}

#[derive(serde::Serialize, serde::Deserialize)]
pub struct Scanner {
    name: String,
    protocol: ScannerProtocol,
}

#[tauri::command]
pub fn scanner_list() -> Result<Vec<Scanner>, String> {
    let twain = Twain::new().map_err(|e| e.to_string())?;

    let names = twain.get_scanner_names().map_err(|e| e.to_string())?;

    Ok(names
        .into_iter()
        .map(|name| Scanner {
            name,
            protocol: ScannerProtocol::Twain,
        })
        .collect())
}

#[tauri::command]
pub fn scanner_scan(scanner: Scanner) -> Result<Vec<String>, String> {
    let images = match scanner.protocol {
        ScannerProtocol::Twain => {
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
