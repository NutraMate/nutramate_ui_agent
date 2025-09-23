use crate::image::{convert_image, dib_to_bmp};
use crate::scanner::{
    dtwain::*, global_free, global_unlock, Scannable, Scanner, ScannerAPI, IMAGE_BIT_DEPTH,
};
use anyhow::{anyhow, Result};
use image::ImageFormat;
use thiserror::Error;
use widestring::WideCString;
use windows::core::PCWSTR;
use windows::Win32::{
    Foundation::HGLOBAL,
    System::Memory::{GlobalLock, GlobalSize},
};

#[derive(Debug, Error)]
pub enum TwainError {
    #[error("DTWAIN error: {0} ({1})")]
    DtwainError(String, i32),

    #[error("No error")]
    NoError,
}

pub struct Twain {}

impl Scannable for Twain {
    fn get_scanners(&self) -> Result<Vec<Scanner>> {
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

        Ok(names
            .into_iter()
            .map(|name| Scanner {
                id: name.clone(),
                name,
                api: ScannerAPI::Twain,
            })
            .collect())
    }

    fn acquire_images(&self, scanner: &Scanner) -> Result<Vec<Vec<u8>>> {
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
}

impl Twain {
    pub fn new() -> Result<Self> {
        if unsafe { DTWAIN_SysInitialize() } == 0 {
            return Err(Self::get_last_error()?.into());
        }

        Ok(Self {})
    }

    /// Select the scanner source given by the `Scanner` struct.
    ///
    /// # Errors
    ///
    /// Returns an error if the scanner source could not be selected.
    fn select(&self, scanner: &Scanner) -> Result<DTWAIN_SOURCE> {
        let name = WideCString::from_str(scanner.id.as_str())?;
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
            global_unlock(handle)?;
            global_free(handle)?;

            return Err(Self::get_last_error()?.into());
        }

        let image = unsafe { std::slice::from_raw_parts(image_ptr as *const u8, image_size) };
        let image = dib_to_bmp(image)?;
        let image = convert_image(&image, Some(ImageFormat::Bmp), ImageFormat::Jpeg)?;

        global_unlock(handle)?;
        global_free(handle)?;

        Ok(image)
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
            if DTWAIN_SetPixelType(source, DTWAIN_PT_GRAY, IMAGE_BIT_DEPTH as i32, DTWAIN_TRUE)
                == DTWAIN_FALSE
            {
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

        Ok(TwainError::DtwainError(message, error_code))
    }
}

impl Drop for Twain {
    fn drop(&mut self) {
        unsafe {
            DTWAIN_SysDestroy();
        }
    }
}
