use tokio::fs;
use std::path::PathBuf;
use std::ffi::OsString;


/// Generates a unique path by appending a number to the file name if the file already exists.
///
/// If the file already exists, the function will append a number starting from 1 to the file name
/// until it finds a name that does not exist. The number is appended right before the file extension
/// (if any).
///
/// If the file does not exist, the function will return the original path.
///
/// # Errors
///
/// The function will return an error if the path is invalid or if there's an error while checking
/// the file existence.
///
/// # Examples
///
/// ```rust
/// // if the given path is already unique (a.k.a doesn't exist in the file system)
/// assert_eq!(get_unique_path("path/to/file.txt").await.unwrap(), "path/to/file.txt");
/// 
/// // if the given path is not unique
/// assert_eq!(get_unique_path("path/to/file.txt").await.unwrap(), "path/to/file_1.txt");
/// assert_eq!(get_unique_path("path/to/file.txt_1.txt").await.unwrap(), "path/to/file.txt_2.txt");
/// assert_eq!(get_unique_path("path/to/file.txt_2.txt").await.unwrap(), "path/to/file.txt_3.txt");
/// ```
#[tauri::command]
pub async fn get_unique_path(path: String) -> Result<String, String> {
    let original_path = PathBuf::from(&path);

    let parent = original_path
        .parent()
        .ok_or(format!("Invalid path '{path}': no parent directory"))?;

    let stem = match original_path.file_stem() {
        Some(stem) => stem,
        None => return Err(format!("Invalid path '{path}': no file name")),
    };

    let ext = original_path.extension().unwrap_or_default();

    let mut candidate = original_path.clone();
    let mut counter = 1;

    while fs::try_exists(&candidate).await.map_err(|e| format!("Failed to check file existence at '{path}': {e}"))? {
        let mut new_name = OsString::new();
        new_name.push(stem);
        new_name.push(format!("_{counter}"));
        new_name.push(".");
        new_name.push(ext);

        candidate = parent.join(new_name);
        counter += 1;
    }

    Ok(candidate.to_string_lossy().into_owned())
}

#[cfg(test)]
mod tests {
    use super::*;
    use tempfile::tempdir;
    use tokio::fs;

    #[tokio::test]
    async fn test_get_unique_path() {
        let tmp_dir = tempdir().expect("create temp dir");
        let base_path = tmp_dir.path();

        let file_path = base_path.join("file.txt.txt");
        fs::write(&file_path, b"").await.expect("write file.txt");

        let file1_path = base_path.join("file.txt_1.txt");
        fs::write(&file1_path, b"").await.expect("write file.txt_1.txt");

        let input = file_path.to_string_lossy().to_string();
        let result = get_unique_path(input).await.expect("unique path");

        let expected = base_path.join("file.txt_2.txt").to_string_lossy().to_string();
        assert_eq!(result, expected);
    }
}
