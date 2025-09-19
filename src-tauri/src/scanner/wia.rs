use anyhow::Result;
use thiserror::Error;
use windows::Win32::Devices::ImageAcquisition::{IWiaDevMgr2, WiaDevMgr2};
use windows::Win32::Foundation::{E_INVALIDARG, E_OUTOFMEMORY, E_UNEXPECTED, S_FALSE, S_OK};
use windows::Win32::System::Com::{
    CoCreateInstance, CoInitializeEx, CoUninitialize, CLSCTX_LOCAL_SERVER, COINIT_APARTMENTTHREADED,
};

use crate::scanner::{Scannable, Scanner};

#[derive(Debug, Error)]
pub enum WiaError {
    #[error("Invalid arguments")]
    InvalidArguments,

    #[error("Out of memory")]
    OutOfMemory,

    #[error("Unexpected error")]
    Unexpected,

    #[error("Unknown error ({0})")]
    Unknown(i32),
}

struct Wia {
    device_manager: IWiaDevMgr2,
}

impl Scannable for Wia {
    fn get_scanner_names(&self) -> Result<Vec<String>> {
        todo!()
    }

    fn acquire_images(&self, scanner: &Scanner) -> Result<Vec<Vec<u8>>> {
        todo!()
    }
}

impl Wia {
    /// Creates a new WIA scanner.
    ///
    /// Initializes COM and creates a new IWIADevMgr2 instance. If the initialization or creation fails,
    /// an error is returned with the corresponding error code.
    pub fn new() -> Result<Self> {
        match unsafe { CoInitializeEx(None, COINIT_APARTMENTTHREADED) } {
            S_OK | S_FALSE => Ok(()),
            E_INVALIDARG => Err(WiaError::InvalidArguments),
            E_OUTOFMEMORY => Err(WiaError::OutOfMemory),
            E_UNEXPECTED => Err(WiaError::Unexpected),
            hr => Err(WiaError::Unknown(hr.0)),
        }?;

        let device_manager: IWiaDevMgr2 =
            unsafe { CoCreateInstance(&WiaDevMgr2, None, CLSCTX_LOCAL_SERVER) }?;

        Ok(Self { device_manager })
    }
}

impl Drop for Wia {
    fn drop(&mut self) {
        unsafe {
            CoUninitialize();
        }
    }
}
