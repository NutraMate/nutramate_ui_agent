pub mod commands;
pub mod image;
pub mod pdf;
pub mod scanner;
pub mod storage;
pub mod utils;

pub use commands::{copy_directory, decode_base64, get_unique_path};
use pdf::{pdf_delete_pages, pdf_num_pages, pdf_thumbnails};
use scanner::{scanner_list, scanner_scan};
use storage::{get_prescription_paths, load_works};
use tauri::Manager;

// Learn more about Tauri commands at https://tauri.app/develop/calling-rust/

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            // When the user runs the second instance of the app, focus on the main window of the already running first instance
            let _ = app
                .get_webview_window("main")
                .expect("no main window")
                .set_focus();
        }))
        .plugin(tauri_plugin_upload::init())
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_store::Builder::new().build())
        .plugin(tauri_plugin_shell::init())
        .plugin(
            tauri_plugin_updater::Builder::new()
                .default_version_comparator(|current, update| update.version != current)
                .build(),
        )
        .plugin(tauri_plugin_http::init())
        .plugin(tauri_plugin_process::init())
        .plugin(tauri_plugin_fs::init())
        .plugin(tauri_plugin_opener::init())
        .plugin(tauri_plugin_log::Builder::new().build())
        .invoke_handler(tauri::generate_handler![
            get_unique_path,
            copy_directory,
            get_prescription_paths,
            load_works,
            decode_base64,
            pdf_num_pages,
            pdf_delete_pages,
            pdf_thumbnails,
            scanner_list,
            scanner_scan,
        ])
        .run(tauri::generate_context!())
        .expect("error while running application");
}
