use crate::scanner::dtwain::*;
use anyhow::{anyhow, Result};
use log::error;
use thiserror::Error;
use widestring::{U16CString, WideCStr};
use windows::Win32::{
    Foundation::{GlobalFree, HGLOBAL},
    System::Memory::{GlobalLock, GlobalSize, GlobalUnlock},
};

#[derive(Debug, Error)]
pub enum TwainError {
    #[error("Failed to initialize DTWAIN")]
    InitializationFailed,

    #[error("No scanner source selected")]
    NoSourceSelected,

    #[error("Image acquisition failed: {0}")]
    AcquisitionFailed(String),

    #[error("DTWAIN error {0}: {1}")]
    DtwainError(i32, String),
}

pub struct Twain {
    source: Option<DTWAIN_SOURCE>,
}

impl Twain {
    pub fn new() -> Result<Self> {
        if unsafe { DTWAIN_SysInitialize() } == 0 {
            return Err(Self::get_last_error()?.into());
        }

        Ok(Self { source: None })
    }

    /// Select a scanner source (shows UI for user selection)
    pub fn select_source(&mut self) -> Result<()> {
        let source = unsafe { DTWAIN_SelectSource() };

        if source.is_null() {
            return Err(TwainError::NoSourceSelected.into());
        }

        self.source = Some(source);
        Ok(())
    }

    /// Acquire DIB images from the selected scanner source and save them to the given path.
    ///
    /// # Errors
    ///
    /// Returns an error if the scanner source has not been selected beforehand.
    ///
    /// Returns an error if the image acquisition fails.
    pub fn acquire_images_and_save(&self, path: &str) -> Result<()> {
        if self.source.is_none() {
            return Err(anyhow!(
                "Cannot acquire images without selecting source first."
            ));
        }

        self.set_source_settings()?;

        let mut status = 0;
        let path = U16CString::from_str(path).unwrap();
        if unsafe {
            DTWAIN_AcquireFile(
                self.source.unwrap(),
                windows::core::PCWSTR(path.as_ptr()),
                DTWAIN_BMP,
                DTWAIN_USENAME,
                DTWAIN_PT_DEFAULT,
                DTWAIN_ACQUIREALL,
                DTWAIN_FALSE,
                DTWAIN_FALSE,
                &mut status,
            )
        } == DTWAIN_FALSE
            && status != DTWAIN_TN_ACQUIRECANCELLED
        {
            return Err(anyhow!("Failed to acquire images ({status})"));
        }

        Ok(())
    }

    /// Acquire DIB images from the selected scanner source and return them as a vector of byte vectors.
    ///
    /// # Errors
    ///
    /// Returns an error if the scanner source has not been selected beforehand.
    ///
    /// Returns an error if the image acquisition fails.
    pub fn acquire_images(&self) -> Result<Vec<Vec<u8>>> {
        if self.source.is_none() {
            return Err(anyhow!(
                "Cannot acquire images without selecting source first."
            ));
        }

        self.set_source_settings()?;

        let mut status = 0;

        let acquire_array = unsafe {
            DTWAIN_AcquireNative(
                self.source.unwrap(),
                DTWAIN_PT_DEFAULT,
                DTWAIN_ACQUIREALL,
                DTWAIN_FALSE,
                DTWAIN_FALSE,
                &mut status,
            )
        };

        if acquire_array.is_null() {
            if status == 0 || status == DTWAIN_TN_ACQUIRECANCELLED {
                return Ok(vec![]);
            }
            return Err(anyhow!("Failed to acquire images ({status})"));
        }

        let num_acquisitions = unsafe { DTWAIN_ArrayGetCount(acquire_array) };

        if num_acquisitions == DTWAIN_FAILURE1 {
            return Err(Self::get_last_error()?.into());
        }

        let mut images: Vec<Vec<u8>> = vec![];

        for i in 0..num_acquisitions {
            let num_images = unsafe { DTWAIN_GetNumAcquiredImages(acquire_array, i) };

            for j in 0..num_images {
                let handle = unsafe { DTWAIN_GetAcquiredImage(acquire_array, i, j) };
                images.push(Self::get_image(HGLOBAL(handle))?);
            }
        }

        if unsafe { DTWAIN_DestroyAcquisitionArray(acquire_array, DTWAIN_TRUE) } == DTWAIN_FALSE {
            return Err(Self::get_last_error()?.into());
        }

        Ok(images)
    }

    /// Gets the image associated with the given handle.
    ///
    /// # Errors
    ///
    /// Returns an error if the handle is invalid, or if the image cannot be retrieved.
    fn get_image(handle: HGLOBAL) -> Result<Vec<u8>> {
        if handle.is_invalid() {
            return Err(Self::get_last_error()?.into());
        }

        let image_ptr = unsafe { GlobalLock(handle) };

        if image_ptr.is_null() {
            return Err(Self::get_last_error()?.into());
        }

        let image_size = unsafe { GlobalSize(handle) };
        if image_size == 0 {
            Self::global_unlock(handle)?;
            Self::global_free(handle)?;

            return Err(Self::get_last_error()?.into());
        }

        let image =
            unsafe { std::slice::from_raw_parts(image_ptr as *const u8, image_size).to_vec() };

        Self::global_unlock(handle)?;
        Self::global_free(handle)?;

        Ok(image)
    }

    /// Releases a lock on a global memory object.
    ///
    /// See [MSDN GlobalUnlock](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-globalunlock) for more information.
    ///
    /// # Errors
    ///
    /// If the lock count reaches 0, this function will return Ok. Otherwise, it will return an error with the last error code.
    fn global_unlock(handle: HGLOBAL) -> Result<()> {
        let unlock_result = unsafe { GlobalUnlock(handle) };

        if let Err(error) = unlock_result {
            // GlobalUnlock() returns Err with error code 0 when the lock count reaches 0.
            // https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-globalunlock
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
    fn global_free(handle: HGLOBAL) -> Result<()> {
        let free_result = unsafe { GlobalFree(Some(handle)) };

        if let Err(error) = free_result {
            // GlobalFree() can return Err with error code 0 even if it was successfully freed.
            // https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-globalfree
            if error.code().0 != 0 {
                return Err(error.into());
            }
        }

        Ok(())
    }

    fn set_source_settings(&self) -> Result<()> {
        if self.source.is_none() {
            return Err(anyhow!(
                "Cannot set source settings without selecting source first."
            ));
        }

        if unsafe { DTWAIN_EnableDuplex(self.source.unwrap(), DTWAIN_FALSE) } == DTWAIN_FALSE {
            return Err(Self::get_last_error()?.into());
        };
        Ok(())
    }

    fn get_last_error() -> Result<TwainError> {
        let error_code = unsafe { DTWAIN_GetLastError() };

        if error_code == DTWAIN_NO_ERROR {
            return Ok(TwainError::DtwainError(0, "No error".to_string()));
        }

        let max_len = 256;
        let mut buf: Vec<u16> = vec![0; max_len];
        unsafe {
            DTWAIN_GetErrorString(
                error_code,
                LPTSTR::from_raw(buf.as_mut_ptr()),
                max_len as LONG,
            );
        }

        let message = unsafe { WideCStr::from_ptr_str(buf.as_ptr()) }
            .to_string()
            .map_err(|e| anyhow!("Failed to convert wide string: {e}"))?;

        Ok(TwainError::DtwainError(error_code, message))
    }
}

impl Drop for Twain {
    fn drop(&mut self) {
        unsafe {
            DTWAIN_SysDestroy();
        }
    }
}
