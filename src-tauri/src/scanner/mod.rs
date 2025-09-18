pub mod dtwain;
pub mod twain;

use crate::scanner::twain::Twain;

#[tauri::command]
pub fn scanner_scan() {
    let mut twain = Twain::new().unwrap();

    twain.select_source().unwrap();

    // twain.acquire_images_and_save("test.dib").unwrap();
    let images = twain.acquire_images().unwrap();

    for (i, image) in images.iter().enumerate() {
        std::fs::write(format!("test_{i}.dib"), image).unwrap();
    }
}
