use crate::scanner::dtwain::*;
use anyhow::{anyhow, Result};
use log::error;
use thiserror::Error;
use widestring::WideCStr;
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
    dtwain_handle: DTWAIN_HANDLE,
    source: Option<DTWAIN_SOURCE>,
}

impl Twain {
    pub fn new() -> Result<Self> {
        let handle = unsafe { DTWAIN_SysInitialize() };

        if handle.is_null() {
            return Err(TwainError::InitializationFailed.into());
        }

        Ok(Self {
            dtwain_handle: handle,
            source: None,
        })
    }

    /// Select a scanner source (shows UI for user selection)
    pub fn select_source(&mut self) -> Result<()> {
        let source = unsafe { DTWAIN_SelectSource() };

        if source.is_null() {
            println!("test0");
            return Err(TwainError::NoSourceSelected.into());
        }

        self.source = Some(source);
        Ok(())
    }

    pub fn acquire_images(&self) -> Result<Vec<Vec<u8>>> {
        if self.source.is_none() {
            return Err(anyhow!(
                "Cannot acquire images without selecting source first."
            ));
        }

        // if unsafe { DTWAIN_SetCompressionType(self.source.unwrap(), DTWAIN_CP_JPEG, DTWAIN_TRUE) }
        //     == DTWAIN_FALSE
        // {
        //     return Err(self.get_last_error()?.into());
        // }

        let mut status = 0;
        let acquire_array = unsafe {
            DTWAIN_AcquireNative(
                self.source.unwrap(),
                DTWAIN_PT_DEFAULT,
                -1,
                DTWAIN_TRUE,
                DTWAIN_FALSE,
                &mut status,
            )
        };

        // if acquire_array.is_null() {
        //     return Err(anyhow!("Failed to acquire images: {status}"));
        // }

        let num_acquisitions = unsafe { DTWAIN_ArrayGetCount(acquire_array) };

        if num_acquisitions == DTWAIN_FAILURE1 {
            return Err(self.get_last_error()?.into());
        }

        let mut images: Vec<Vec<u8>> = vec![];

        for i in 0..num_acquisitions {
            let num_images = unsafe { DTWAIN_GetNumAcquiredImages(acquire_array, i) };

            for j in 0..num_images {
                let image_handle = unsafe { DTWAIN_GetAcquiredImage(acquire_array, i, j) };
                let image_handle = HGLOBAL(image_handle);
                if image_handle.is_invalid() {
                    return Err(self.get_last_error()?.into());
                }

                let image_ptr = unsafe { GlobalLock(image_handle) };

                if image_ptr.is_null() {
                    return Err(self.get_last_error()?.into());
                }

                let image_size = unsafe { GlobalSize(image_handle) };
                if image_size == 0 {
                    unsafe {
                        GlobalUnlock(image_handle)?;
                        GlobalFree(Some(image_handle))?
                    };
                    return Err(self.get_last_error()?.into());
                }

                images.push(unsafe {
                    std::slice::from_raw_parts(image_ptr as *const u8, image_size).to_vec()
                });

                unsafe {
                    GlobalUnlock(image_handle)?;
                    GlobalFree(Some(image_handle))?
                };
            }
        }

        if unsafe { DTWAIN_DestroyAcquisitionArray(acquire_array, DTWAIN_TRUE) } == DTWAIN_FALSE {
            return Err(self.get_last_error()?.into());
        }

        Ok(images)
    }

    /// Get the last DTWAIN error
    fn get_last_error(&self) -> Result<TwainError> {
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
        if !self.dtwain_handle.is_null() {
            unsafe {
                DTWAIN_SysDestroy();
            }
        }
    }
}
