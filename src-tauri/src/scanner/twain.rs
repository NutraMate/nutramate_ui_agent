use crate::scanner::dtwain::*;
use anyhow::Result;
use log::error;
use thiserror::Error;
use widestring::WideCString;

#[derive(Debug, Error)]
pub enum TwainError {
    #[error("Failed to initialize DTWAIN")]
    InitializationFailed,

    #[error("No scanner source selected")]
    NoSourceSelected,

    #[error("Failed to open scanner source")]
    SourceOpenFailed,

    #[error("Failed to close scanner source")]
    SourceCloseFailed,

    #[error("Image acquisition failed: {0}")]
    AcquisitionFailed(String),

    #[error("Invalid file path provided: {0}")]
    InvalidFilePath(String),

    #[error("DTWAIN error {0}: {1}")]
    DtwainError(i32, String),
}

#[derive(Debug, Clone)]
pub struct ScanSettings {
    pub pixel_type: i32,
    pub file_type: i32,
    pub show_ui: bool,
    pub max_pages: i32,
}

impl Default for ScanSettings {
    fn default() -> Self {
        Self {
            pixel_type: DTWAIN_PIXEL_RGB,
            file_type: DTWAIN_FF_PNG,
            show_ui: true,
            max_pages: 1,
        }
    }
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
            return Err(TwainError::NoSourceSelected.into());
        }

        self.source = Some(source);
        Ok(())
    }

    /// Open the currently selected source
    pub fn open_source(&self) -> Result<()> {
        match self.source {
            Some(source) => {
                let result = unsafe { DTWAIN_OpenSource(source) };
                if result == 0 {
                    let error = self.get_last_error()?;
                    error!("Failed to open source: {error}");
                    return Err(TwainError::SourceOpenFailed.into());
                }
                Ok(())
            }
            None => Err(TwainError::NoSourceSelected.into()),
        }
    }

    /// Close the currently opened source
    pub fn close_source(&self) -> Result<()> {
        match self.source {
            Some(source) => {
                let result = unsafe { DTWAIN_CloseSource(source) };
                if result == 0 {
                    return Err(TwainError::SourceCloseFailed.into());
                }
                Ok(())
            }
            None => Err(TwainError::NoSourceSelected.into()),
        }
    }

    /// Check if source is currently open
    pub fn is_source_open(&self) -> bool {
        match self.source {
            Some(source) => {
                let result = unsafe { DTWAIN_IsSourceOpen(source) };
                result != 0
            }
            None => false,
        }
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
            DTWAIN_GetErrorString(error_code, LPTSTR::from_raw(buf.as_mut_ptr()), 1024);
        }

        let message = WideCString::from_vec(buf)?;
        Ok(TwainError::DtwainError(error_code, message.to_string()?))
    }
}

impl Drop for Twain {
    fn drop(&mut self) {
        if self.source.is_some() && self.is_source_open() {
            let _ = self.close_source();
        }

        if !self.dtwain_handle.is_null() {
            unsafe {
                DTWAIN_SysDestroy();
            }
        }
    }
}

// Convenience functions for common scan operations
impl Twain {
    /// Create scanner settings for different common scenarios
    pub fn settings_color_document() -> ScanSettings {
        ScanSettings {
            pixel_type: DTWAIN_PIXEL_RGB,
            file_type: DTWAIN_FF_PNG,
            show_ui: false,
            max_pages: 1,
        }
    }

    pub fn settings_grayscale_document() -> ScanSettings {
        ScanSettings {
            pixel_type: DTWAIN_PIXEL_GRAY,
            file_type: DTWAIN_FF_PNG,
            show_ui: false,
            max_pages: 1,
        }
    }

    pub fn settings_black_white_document() -> ScanSettings {
        ScanSettings {
            pixel_type: DTWAIN_PIXEL_BW,
            file_type: DTWAIN_FF_PNG,
            show_ui: false,
            max_pages: 1,
        }
    }

    pub fn settings_pdf_multipage() -> ScanSettings {
        ScanSettings {
            pixel_type: DTWAIN_PIXEL_RGB,
            file_type: DTWAIN_FF_PDF,
            show_ui: true,
            max_pages: 0, // 0 means unlimited pages
        }
    }
}
