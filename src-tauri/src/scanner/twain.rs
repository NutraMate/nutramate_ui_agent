use crate::scanner::{dtwain::*, Scanner};
use anyhow::{anyhow, Result};
use log::error;
use thiserror::Error;
use widestring::WideCString;
use windows::core::PCWSTR;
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

    #[error("No error")]
    NoError,
}

pub struct Twain {}

impl Twain {
    pub fn new() -> Result<Self> {
        if unsafe { DTWAIN_SysInitialize() } == 0 {
            return Err(Self::get_last_error()?.into());
        }

        Ok(Self {})
    }

    pub fn get_scanner_names(&self) -> Result<Vec<String>> {
        let initial_size = 5;
        let mut array = unsafe { DTWAIN_ArrayCreate(DTWAIN_ARRAYSOURCE, initial_size) };
        if array.is_null() {
            return Err(Self::get_last_error()?.into());
        }

        if unsafe { DTWAIN_EnumSources(&mut array) } == DTWAIN_FALSE {
            let error = Self::get_last_error()?;
            if let TwainError::NoError = error {
                return Ok(vec![]);
            }
        };

        let mut names = vec![];
        let num_sources = unsafe { DTWAIN_ArrayGetCount(array) };

        for i in 0..num_sources {
            let mut source: DTWAIN_SOURCE = std::ptr::null_mut();

            if unsafe { DTWAIN_ArrayGetAt(array, i, &mut source as *mut DTWAIN_SOURCE as LPVOID) }
                == DTWAIN_FALSE
            {
                Self::destroy_array(array)?;
                return Err(Self::get_last_error()?.into());
            }

            let max_len = 128;
            let mut buf = vec![0; max_len];
            if unsafe {
                DTWAIN_GetSourceProductName(
                    source,
                    LPTSTR::from_raw(buf.as_mut_ptr()),
                    max_len as LONG,
                )
            } == DTWAIN_FAILURE1
            {
                Self::destroy_array(array)?;
                return Err(Self::get_last_error()?.into());
            }

            names.push(unsafe { WideCString::from_ptr_str(buf.as_ptr()).to_string()? });
        }

        Self::destroy_array(array)?;

        Ok(names)
    }

    /// Acquires JPG images from the given scanner and saves them to the given path.
    ///
    /// If the acquisition is cancelled, an empty vector is returned. If the acquisition fails,
    /// an error is returned with the last error code.
    pub fn acquire_images_and_save(&self, scanner: &Scanner, path: &str) -> Result<()> {
        let source = self.select(scanner)?;
        self.set_settings(source)?;

        let mut status = 0;
        let path = WideCString::from_str(path)?;
        if unsafe {
            DTWAIN_AcquireFile(
                source,
                PCWSTR(path.as_ptr()),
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

    /// Acquires DIB images from the given scanner.
    ///
    /// If the acquisition is cancelled, an empty vector is returned. If the acquisition fails,
    /// an error is returned with the last error code.
    ///
    /// # Errors
    ///
    /// Returns an error if the acquisition fails, or if the images cannot be retrieved.
    pub fn acquire_images(&self, scanner: &Scanner) -> Result<Vec<Vec<u8>>> {
        let source = self.select(scanner)?;
        self.set_settings(source)?;

        let mut status = 0;

        let acquire_array = unsafe {
            DTWAIN_AcquireNative(
                source,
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

    /// Select the scanner source given by the `Scanner` struct.
    ///
    /// # Errors
    ///
    /// Returns an error if the scanner source could not be selected.
    fn select(&self, scanner: &Scanner) -> Result<DTWAIN_SOURCE> {
        let name = WideCString::from_str(scanner.name.as_str())?;
        let source = unsafe { DTWAIN_SelectSourceByName(PCWSTR(name.as_ptr())) };

        if source.is_null() {
            return Err(Self::get_last_error()?.into());
        }

        Ok(source)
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
            if error.code().0 != 0 {
                return Err(error.into());
            }
        }

        Ok(())
    }

    /// Sets the source settings
    ///
    /// Returns an error if the source has not been selected yet, or if the settings could not be set.
    ///
    /// # Errors
    ///
    /// If the source has not been selected yet, an error is returned with the last error code.
    /// If the settings could not be set, an error is returned with the last error code.
    fn set_settings(&self, source: DTWAIN_SOURCE) -> Result<()> {
        unsafe {
            if DTWAIN_EnableDuplex(source, DTWAIN_FALSE) == DTWAIN_FALSE {
                return Err(Self::get_last_error()?.into());
            };

            // Allow grayscale for anti-aliasing
            let bit_depth = 8;
            if DTWAIN_SetPixelType(source, DTWAIN_PT_GRAY, bit_depth, DTWAIN_TRUE) == DTWAIN_FALSE {
                return Err(Self::get_last_error()?.into());
            }
        }

        Ok(())
    }

    /// Destroys the given array and releases any associated resources.
    ///
    /// Returns an error if the array could not be destroyed.
    fn destroy_array(array: DTWAIN_ARRAY) -> Result<()> {
        if unsafe { DTWAIN_ArrayDestroy(array) } == DTWAIN_FALSE {
            return Err(Self::get_last_error()?.into());
        }

        Ok(())
    }

    /// Returns the last error code from the DTWAIN library, along with a string description of the error.
    ///
    /// If the last error code is `DTWAIN_NO_ERROR`, then `Ok(TwainError::NoError)` is returned.
    ///
    /// Otherwise, a `TwainError` is returned with the error code and message string.
    fn get_last_error() -> Result<TwainError> {
        let error_code = unsafe { DTWAIN_GetLastError() };

        if error_code == DTWAIN_NO_ERROR {
            return Ok(TwainError::NoError);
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

        let message = unsafe { WideCString::from_ptr_str(buf.as_ptr()).to_string()? };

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
