pub mod dtwain;
pub mod twain;

use crate::scanner::twain::Twain;

#[tauri::command]
pub fn scanner_scan() {
    let mut twain = Twain::new().unwrap();
    twain.select_source().unwrap();
}
