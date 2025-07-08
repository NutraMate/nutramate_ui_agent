use base64::Engine as _;
use std::ffi::OsString;
use std::path::PathBuf;
use tauri::ipc::Response;
use tokio::fs;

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

    while fs::try_exists(&candidate)
        .await
        .map_err(|e| format!("Failed to check file existence at '{path}': {e}"))?
    {
        let mut new_name = OsString::new();
        new_name.push(stem);
        new_name.push("_");
        new_name.push(counter.to_string());
        new_name.push(".");
        new_name.push(ext);

        candidate = parent.join(new_name);
        counter += 1;
    }

    Ok(candidate.to_string_lossy().into_owned())
}

/// Copies a directory recursively.
///
/// # Errors
///
/// * If the source is not a directory or does not exist.
/// * If the destination directory already exists.
/// * If there is an error reading the source or writing the destination.
///
/// # Examples
///
/// ```rust
/// copy_directory("/path/to/src", "/path/to/dst").await.unwrap();
/// ```
#[tauri::command]
pub async fn copy_directory(src: String, dst: String) -> Result<(), String> {
    let src_path = PathBuf::from(&src);
    let dst_path = PathBuf::from(&dst);

    if !fs::metadata(&src_path)
        .await
        .map(|m| m.is_dir())
        .unwrap_or(false)
    {
        return Err(format!(
            "Source is not a directory or does not exist: {src}"
        ));
    }

    let mut stack = vec![(src_path.clone(), dst_path.clone())];

    while let Some((current_src, current_dst)) = stack.pop() {
        fs::create_dir_all(&current_dst)
            .await
            .map_err(|e| format!("Failed to create directory at '{current_dst:?}': {e}"))?;

        let mut entries = fs::read_dir(&current_src)
            .await
            .map_err(|e| format!("Failed to read dir '{current_src:?}': {e}"))?;

        while let Some(entry) = entries.next_entry().await.map_err(|e| e.to_string())? {
            let src_entry_path = entry.path();
            let dst_entry_path = current_dst.join(entry.file_name());

            let metadata = entry
                .metadata()
                .await
                .map_err(|e| format!("Failed to get metadata for '{src_entry_path:?}': {e}"))?;

            if metadata.is_dir() {
                stack.push((src_entry_path, dst_entry_path));
            } else if metadata.is_file() {
                fs::copy(&src_entry_path, &dst_entry_path)
                    .await
                    .map_err(|e| format!("Failed to copy file: {e}"))?;
            }
        }
    }

    Ok(())
}

/// Decodes a base64 string to a raw binary response.
///
/// This command decodes a base64 string given as a parameter and returns a raw binary response.
///
/// # Errors
///
/// If the base64 decoding fails, an error is returned.
///
/// # Examples
///
/// ```rust
/// let base64_string = "SGVsbG8sIHdvcmxkIQ==";
/// let response = decode_base64(base64_string).unwrap();
/// assert_eq!(response.payload(), b"Hello, world!");
/// ```
#[tauri::command]
pub fn decode_base64(data: String) -> Result<Response, String> {
    let data = base64::engine::general_purpose::STANDARD.decode(data);

    match data {
        Ok(data) => Ok(Response::new(data)),
        Err(e) => Err(e.to_string()),
    }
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
        fs::write(&file1_path, b"")
            .await
            .expect("write file.txt_1.txt");

        let input = file_path.to_string_lossy().to_string();
        let result = get_unique_path(input).await.expect("unique path");

        let expected = base_path
            .join("file.txt_2.txt")
            .to_string_lossy()
            .to_string();
        assert_eq!(result, expected);
    }

    #[tokio::test]
    async fn test_copy_directory() {
        // Create a temporary source directory
        let src_dir = tempdir().expect("failed to create src temp dir");
        let src_path = src_dir.path();

        // Create a nested structure with one file and one subdir + file
        let file_path = src_path.join("file.txt");
        fs::write(&file_path, "hello world")
            .await
            .expect("failed to create file.txt");

        let subdir_path = src_path.join("subdir");
        fs::create_dir(&subdir_path)
            .await
            .expect("failed to create subdir");

        let subfile_path = subdir_path.join("inner.txt");
        fs::write(&subfile_path, "nested")
            .await
            .expect("failed to create inner.txt");

        // Create a temporary destination directory (empty)
        let dst_dir = tempdir().expect("failed to create dst temp dir");
        let dst_path = dst_dir.path().join("copied");

        // Call the async function
        let result = copy_directory(
            src_path.to_string_lossy().to_string(),
            dst_path.to_string_lossy().to_string(),
        )
        .await;

        assert!(result.is_ok(), "copy_directory failed: {:?}", result);

        // Check that the file exists in the destination
        let copied_file = dst_path.join("file.txt");
        assert!(copied_file.exists(), "file.txt not copied");

        let contents = fs::read_to_string(&copied_file)
            .await
            .expect("failed to read copied file");
        assert_eq!(contents.trim(), "hello world");

        // Check the nested file
        let copied_nested = dst_path.join("subdir/inner.txt");
        assert!(copied_nested.exists(), "inner.txt not copied");

        let nested_contents = fs::read_to_string(&copied_nested)
            .await
            .expect("failed to read nested file");
        assert_eq!(nested_contents.trim(), "nested");
    }
}
