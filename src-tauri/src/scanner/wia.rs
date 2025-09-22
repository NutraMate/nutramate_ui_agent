use anyhow::Result;
use thiserror::Error;
use windows::Win32::Devices::ImageAcquisition::{
    IWiaDevMgr2, IWiaPropertyStorage, WiaDevMgr2, WIA_DEVINFO_ENUM_LOCAL, WIA_DIP_DEV_ID,
    WIA_DIP_DEV_NAME,
};

use windows::Win32::Foundation::{E_INVALIDARG, E_OUTOFMEMORY, E_UNEXPECTED, S_FALSE, S_OK};
use windows::Win32::System::Com::{
    CoCreateInstance, CoInitializeEx, CoUninitialize, CLSCTX_LOCAL_SERVER, COINIT_APARTMENTTHREADED,
};

use windows::Win32::System::Com::StructuredStorage::{
    FreePropVariantArray, PROPSPEC, PROPSPEC_0, PROPVARIANT, PRSPEC_PROPID,
};

use crate::scanner::{Scannable, Scanner, ScannerAPI};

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

pub struct Wia {
    device_manager: IWiaDevMgr2,
}

impl Scannable for Wia {
    fn get_scanners(&self) -> Result<Vec<Scanner>> {
        let device_info = unsafe {
            self.device_manager
                .EnumDeviceInfo(WIA_DEVINFO_ENUM_LOCAL as i32)
        }?;

        let mut scanners = vec![];

        loop {
            let mut property_storage: Option<IWiaPropertyStorage> = None;
            let mut count = 0;
            unsafe { device_info.Next(1, &mut property_storage, &mut count)? };
            if property_storage.is_none() || count == 0 {
                break;
            }

            let property_storage = property_storage.unwrap();

            let prop_specs = [
                PROPSPEC {
                    ulKind: PRSPEC_PROPID,
                    Anonymous: PROPSPEC_0 {
                        propid: WIA_DIP_DEV_ID,
                    },
                },
                PROPSPEC {
                    ulKind: PRSPEC_PROPID,
                    Anonymous: PROPSPEC_0 {
                        propid: WIA_DIP_DEV_NAME,
                    },
                },
            ];

            let mut prop_variants = vec![PROPVARIANT::default(); prop_specs.len()];

            unsafe {
                property_storage.ReadMultiple(
                    prop_specs.len() as u32,
                    prop_specs.as_ptr(),
                    prop_variants.as_mut_ptr(),
                )?;

                scanners.push(Scanner {
                    id: prop_variants[0]
                        .Anonymous
                        .Anonymous
                        .Anonymous
                        .bstrVal
                        .to_string(),
                    name: prop_variants[1]
                        .Anonymous
                        .Anonymous
                        .Anonymous
                        .bstrVal
                        .to_string(),
                    api: ScannerAPI::Wia,
                });

                FreePropVariantArray(&mut prop_variants)?
            };
        }

        Ok(scanners)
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
