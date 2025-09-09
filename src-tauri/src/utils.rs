use std::path::PathBuf;

use tauri::{AppHandle, Manager};

use anyhow::Result;

pub fn lib_dir(app_handle: &AppHandle) -> Result<PathBuf> {
    Ok(app_handle.path().resource_dir()?)
}
