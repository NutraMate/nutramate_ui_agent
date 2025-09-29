pub mod dtwain;
pub mod escl;
pub mod twain;
pub mod wia;

use std::future::Future;

use windows::Win32::Foundation::{GlobalFree, HGLOBAL};
use windows::Win32::System::Memory::GlobalUnlock;

use crate::scanner::escl::Escl;
use crate::scanner::twain::Twain;
use crate::scanner::wia::Wia;
use crate::utils::to_base64;

use anyhow::Result;

pub const IMAGE_BIT_DEPTH: u32 = 8;

#[derive(Debug, serde::Serialize, serde::Deserialize)]
#[serde(rename_all = "camelCase")]
enum Protocol {
    Twain,
    Wia,
    Escl,
}

#[derive(Debug, serde::Serialize, serde::Deserialize)]
pub struct Scanner {
    id: String,
    name: String,
    protocol: Protocol,
}

pub trait Scannable {
    /// Returns a list of available scanners.
    ///
    /// # Errors
    ///
    /// Returns an error if the list of scanners could not be retrieved.
    fn get_scanners(&self) -> Result<Vec<Scanner>>;

    /// Acquires JPEG images from the given scanner.
    ///
    /// If the acquisition is cancelled, an empty vector is returned. If the acquisition fails,
    /// an error is returned with the last error code.
    ///
    /// # Errors
    ///
    /// Returns an error if the acquisition fails, or if the images cannot be retrieved.
    fn acquire_images(&self, scanner: &Scanner) -> Result<Vec<Vec<u8>>>;
}

pub trait ScannableAsync {
    /// Returns a list of available scanners.
    ///
    /// # Errors
    ///
    /// Returns an error if the list of scanners could not be retrieved.
    fn get_scanners(&self) -> impl Future<Output = Result<Vec<Scanner>>> + Send;

    /// Acquires JPEG images from the given scanner.
    ///
    /// If the acquisition is cancelled, an empty vector is returned. If the acquisition fails,
    /// an error is returned with the last error code.
    ///
    /// # Errors
    ///
    /// Returns an error if the acquisition fails, or if the images cannot be retrieved.
    fn acquire_images(
        &self,
        scanner: &Scanner,
    ) -> impl Future<Output = Result<Vec<Vec<u8>>>> + Send;
}

/// Releases a lock on a global memory object.
///
/// See [MSDN GlobalUnlock](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-globalunlock) for more information.
///
/// # Errors
///
/// If the lock count reaches 0, this function will return Ok. Otherwise, it will return an error with the last error code.
pub fn global_unlock(handle: HGLOBAL) -> Result<()> {
    let unlock_result = unsafe { GlobalUnlock(handle) };

    if let Err(error) = unlock_result {
        // GlobalUnlock() returns Err with error code 0 when the lock count reaches 0.
        if error.code().0 != 0 {
            return Err(error.into());
        }
    }

    Ok(())
}

/// Releases the specified global memory object.
///
/// # Errors
///
/// If the memory object was not successfully freed, this function will return an error with the last error code.
///
/// See [MSDN GlobalFree](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-globalfree) for more information.
pub fn global_free(handle: HGLOBAL) -> Result<()> {
    let free_result = unsafe { GlobalFree(Some(handle)) };

    if let Err(error) = free_result {
        // GlobalFree() can return Err with error code 0 even if it was successfully freed.
        if error.code().0 != 0 {
            return Err(error.into());
        }
    }

    Ok(())
}

#[tauri::command]
pub async fn scanner_list() -> Result<Vec<Scanner>, String> {
    let wia_scanners = Wia::new()
        .map_err(|e| e.to_string())?
        .get_scanners()
        .map_err(|e| e.to_string())?;

    Ok(Twain::new()
        .map_err(|e| e.to_string())?
        .get_scanners()
        .map_err(|e| e.to_string())?
        .into_iter()
        .chain(wia_scanners)
        .chain(
            Escl::new()
                .map_err(|e| e.to_string())?
                .get_scanners()
                .await
                .map_err(|e| e.to_string())?,
        )
        .collect())
}

#[tauri::command]
pub async fn scanner_scan(scanner: Scanner) -> Result<Vec<String>, String> {
    let images = match scanner.protocol {
        Protocol::Twain => {
            let twain = Twain::new().unwrap();

            twain.acquire_images(&scanner)
        }
        Protocol::Wia => {
            let wia = Wia::new().unwrap();

            wia.acquire_images(&scanner)
        }
        Protocol::Escl => {
            let escl = Escl::new().unwrap();

            escl.acquire_images(&scanner).await
        }
    }
    .unwrap();

    let images: Result<Vec<String>> = images
        .iter()
        .enumerate()
        .map(|(i, image)| {
            std::fs::write(format!("test_{i}.jpg"), image)?;
            Ok(to_base64(image))
        })
        .collect();

    images.map_err(|e| e.to_string())
}
