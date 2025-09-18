pub mod dtwain;
pub mod twain;

use crate::scanner::twain::Twain;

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

    let sources = twain.get_sources().map_err(|e| e.to_string())?;

    Ok(sources
        .into_iter()
        .map(|source| Scanner {
            name: source,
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

    for (i, image) in images.iter().enumerate() {
        std::fs::write(format!("test_{i}.dib"), image).unwrap();
    }

    Ok(vec![])
}
