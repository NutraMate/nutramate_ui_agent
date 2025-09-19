use std::path::PathBuf;

use tauri::{AppHandle, Manager};

use anyhow::Result;
use base64::Engine;

pub fn lib_dir(app_handle: &AppHandle) -> Result<PathBuf> {
    Ok(app_handle.path().resource_dir()?)
}

/// Encode the given bytes to a base64 string using the standard encoding.
pub fn to_base64(bytes: &[u8]) -> String {
    base64::engine::general_purpose::STANDARD.encode(bytes)
}
