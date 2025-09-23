use std::cell::RefCell;
use std::mem::ManuallyDrop;
use std::rc::Rc;

use anyhow::{anyhow, Result};
use thiserror::Error;

use image::ImageFormat;

use windows::core::{implement, Error, Interface, BSTR, GUID};
use windows::Win32::Devices::ImageAcquisition::{
    IWiaDevMgr2, IWiaItem2, IWiaPropertyStorage, IWiaTransfer, IWiaTransferCallback,
    IWiaTransferCallback_Impl, WiaDevMgr2, WiaImgFmt_BMP, WiaTransferParams, ALL_PAGES,
    WIA_DATA_GRAYSCALE, WIA_DEVINFO_ENUM_LOCAL, WIA_DIP_DEV_ID, WIA_DIP_DEV_NAME, WIA_DPS_PAGES,
    WIA_IPA_DATATYPE, WIA_IPA_DEPTH, WIA_IPA_FORMAT, WIA_TRANSFER_MSG_END_OF_STREAM,
    WIA_TRANSFER_MSG_END_OF_TRANSFER,
};

use windows::Win32::Foundation::{
    E_INVALIDARG, E_OUTOFMEMORY, E_UNEXPECTED, HGLOBAL, S_FALSE, S_OK,
};
use windows::Win32::System::Com::{
    CoCreateInstance, CoInitializeEx, CoTaskMemAlloc, CoUninitialize, IStream, CLSCTX_LOCAL_SERVER,
    COINIT_APARTMENTTHREADED, STREAM_SEEK_SET,
};

use windows::Win32::System::Com::StructuredStorage::{
    CreateStreamOnHGlobal, FreePropVariantArray, GetHGlobalFromStream, PROPSPEC, PROPSPEC_0,
    PROPVARIANT, PROPVARIANT_0, PROPVARIANT_0_0, PROPVARIANT_0_0_0, PRSPEC_PROPID,
};

use windows::Win32::System::Memory::{GlobalLock, GlobalSize};
use windows::Win32::System::Variant::{VT_CLSID, VT_I4};

use crate::image::convert_image;
use crate::scanner::{global_free, global_unlock, Scannable, Scanner, ScannerAPI, IMAGE_BIT_DEPTH};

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

#[implement(IWiaTransferCallback)]
pub struct TransferCallback {
    stream: IStream,
    image_buffer: Rc<RefCell<Vec<Vec<u8>>>>,
}

impl TransferCallback {
    fn new(image_buffer: Rc<RefCell<Vec<Vec<u8>>>>) -> Result<TransferCallback> {
        Ok(Self {
            stream: unsafe { CreateStreamOnHGlobal(HGLOBAL(std::ptr::null_mut()), true)? },
            image_buffer,
        })
    }
}

#[allow(non_snake_case)]
impl IWiaTransferCallback_Impl for TransferCallback_Impl {
    #[allow(clippy::not_unsafe_ptr_arg_deref)]
    fn TransferCallback(
        &self,
        _flags: i32,
        params: *const WiaTransferParams,
    ) -> windows::core::Result<()> {
        if params.is_null() {
            return Err(Error::new(E_INVALIDARG, "null pointer for params"));
        }

        let params = unsafe { *params };

        let handle = unsafe { GetHGlobalFromStream(&self.stream)? };

        match params.lMessage as u32 {
            WIA_TRANSFER_MSG_END_OF_STREAM => {
                let stream_ptr = unsafe { GlobalLock(handle) };

                if stream_ptr.is_null() {
                    return Err(Error::new(E_UNEXPECTED, "null pointer for stream"));
                }

                let size = unsafe { GlobalSize(handle) };
                if size <= 1 {
                    // metadata or property stream, not an image
                    global_unlock(handle).map_err(|e| Error::new(E_UNEXPECTED, e.to_string()))?;
                    return Ok(());
                }

                let image =
                    unsafe { std::slice::from_raw_parts(stream_ptr as *const u8, size).to_vec() };

                global_unlock(handle).map_err(|e| Error::new(E_UNEXPECTED, e.to_string()))?;

                self.image_buffer.borrow_mut().push(
                    convert_image(&image, None, ImageFormat::Jpeg)
                        .map_err(|e| Error::new(E_UNEXPECTED, e.to_string()))?,
                );

                return Ok(());
            }
            WIA_TRANSFER_MSG_END_OF_TRANSFER => {
                global_free(handle).map_err(|e| Error::new(E_UNEXPECTED, e.to_string()))?;
            }
            _ => (),
        }

        Ok(())
    }

    fn GetNextStream(
        &self,
        _flags: i32,
        _item_name: &BSTR,
        _full_item_name: &BSTR,
    ) -> windows::core::Result<IStream> {
        unsafe {
            self.stream.Seek(0, STREAM_SEEK_SET, None)?;
            self.stream.SetSize(0)?;
        }

        Ok(self.stream.clone())
    }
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
        let device = unsafe {
            self.device_manager
                .CreateDevice(0, &BSTR::from(&scanner.id))
        }?;

        let iter = unsafe { device.EnumChildItems(None)? };

        let mut item: Option<IWiaItem2> = None;
        let mut count = 0;
        unsafe { iter.Next(1, &mut item, &mut count)? };
        if item.is_none() || count == 0 {
            return Err(anyhow!(
                "Could not find scanner device with id '{}'",
                scanner.id
            ));
        }

        let item = item.unwrap();

        self.set_settings(&item)?;

        let transfer: IWiaTransfer = item.cast()?;
        let images = Rc::new(RefCell::new(vec![]));
        {
            let callback: IWiaTransferCallback = TransferCallback::new(images.clone())?.into();

            unsafe {
                transfer.Download(0, &callback)?;
            }
        }

        Ok(Rc::try_unwrap(images)
            .map_err(|_| anyhow!("Reference count for images vector is not 1"))?
            .into_inner())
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

    fn set_settings(&self, item: &IWiaItem2) -> Result<()> {
        let property_storage: IWiaPropertyStorage = item.cast()?;

        // Allocate memory for the GUID on the heap
        let image_type_guid_ptr = unsafe {
            let ptr = CoTaskMemAlloc(std::mem::size_of::<GUID>());
            if ptr.is_null() {
                return Err(Error::from(E_OUTOFMEMORY).into());
            }
            std::ptr::write(ptr as *mut GUID, WiaImgFmt_BMP);
            ptr as *mut GUID
        };

        let prop_specs = [
            PROPSPEC {
                ulKind: PRSPEC_PROPID,
                Anonymous: PROPSPEC_0 {
                    propid: WIA_DPS_PAGES,
                },
            },
            PROPSPEC {
                ulKind: PRSPEC_PROPID,
                Anonymous: PROPSPEC_0 {
                    propid: WIA_IPA_FORMAT,
                },
            },
            PROPSPEC {
                ulKind: PRSPEC_PROPID,
                Anonymous: PROPSPEC_0 {
                    propid: WIA_IPA_DATATYPE,
                },
            },
            PROPSPEC {
                ulKind: PRSPEC_PROPID,
                Anonymous: PROPSPEC_0 {
                    propid: WIA_IPA_DEPTH,
                },
            },
        ];

        let mut prop_variants = [
            PROPVARIANT {
                Anonymous: PROPVARIANT_0 {
                    Anonymous: ManuallyDrop::new(PROPVARIANT_0_0 {
                        vt: VT_I4,
                        wReserved1: 0,
                        wReserved2: 0,
                        wReserved3: 0,
                        Anonymous: PROPVARIANT_0_0_0 {
                            lVal: ALL_PAGES as i32,
                        },
                    }),
                },
            },
            PROPVARIANT {
                Anonymous: PROPVARIANT_0 {
                    Anonymous: ManuallyDrop::new(PROPVARIANT_0_0 {
                        vt: VT_CLSID,
                        wReserved1: 0,
                        wReserved2: 0,
                        wReserved3: 0,
                        Anonymous: PROPVARIANT_0_0_0 {
                            puuid: image_type_guid_ptr,
                        },
                    }),
                },
            },
            PROPVARIANT {
                Anonymous: PROPVARIANT_0 {
                    Anonymous: ManuallyDrop::new(PROPVARIANT_0_0 {
                        vt: VT_I4,
                        wReserved1: 0,
                        wReserved2: 0,
                        wReserved3: 0,
                        Anonymous: PROPVARIANT_0_0_0 {
                            lVal: WIA_DATA_GRAYSCALE as i32,
                        },
                    }),
                },
            },
            PROPVARIANT {
                Anonymous: PROPVARIANT_0 {
                    Anonymous: ManuallyDrop::new(PROPVARIANT_0_0 {
                        vt: VT_I4,
                        wReserved1: 0,
                        wReserved2: 0,
                        wReserved3: 0,
                        Anonymous: PROPVARIANT_0_0_0 {
                            lVal: IMAGE_BIT_DEPTH as i32,
                        },
                    }),
                },
            },
        ];

        unsafe {
            property_storage.WriteMultiple(
                prop_specs.len() as u32,
                prop_specs.as_ptr(),
                prop_variants.as_ptr(),
                2, // must be >= 2 and < 0x80000000 - https://learn.microsoft.com/en-us/windows/win32/api/propidl/nf-propidl-ipropertystorage-writemultiple
            )?;

            FreePropVariantArray(&mut prop_variants)?;
        }

        Ok(())
    }
}

impl Drop for Wia {
    fn drop(&mut self) {
        unsafe {
            CoUninitialize();
        }
    }
}
