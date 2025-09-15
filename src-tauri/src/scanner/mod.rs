pub mod dtwain;
pub mod twain;

use std::fs;

use crate::scanner::twain::Twain;

#[tauri::command]
pub fn scanner_scan() -> Result<String, String> {
    println!("Thread ID: {:?}", std::thread::current().id());

    let mut twain = Twain::new().map_err(|e| e.to_string())?;
    println!("DTWAIN initialized successfully");

    twain.select_source().map_err(|e| e.to_string())?;
    println!("Source selected successfully");

    let images = twain.acquire_images().map_err(|e| e.to_string())?;
    println!("Images acquired: {} images", images.len());

    if !images.is_empty() {
        std::fs::write("test.jpg", &images[0]).map_err(|e| e.to_string())?;
        Ok(format!("Scanned {} images, saved first one", images.len()))
    } else {
        Err("No images acquired".to_string())
    }
}
