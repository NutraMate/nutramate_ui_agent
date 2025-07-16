mod twain_windows;

use anyhow::{anyhow, Result};
use libloading::{Library, Symbol};
use std::mem::transmute;
use tauri::{path::BaseDirectory, AppHandle, Manager};
use twain_windows::{
    pTW_IDENTITY, TW_STATUS__bindgen_ty_1, DAT_PARENT, DAT_STATUS, DG_CONTROL, DG_IMAGE, MSG_GET,
    MSG_OPENDSM, TWCY_CANADA, TWLG_ENGLISH_CANADIAN, TWON_PROTOCOLMAJOR, TWON_PROTOCOLMINOR,
    TWRC_SUCCESS, TW_IDENTITY, TW_MEMREF, TW_STATUS, TW_UINT16, TW_UINT32, TW_VERSION,
};

use crate::twain::twain_windows::{
    pTW_CAPABILITY, pTW_STATUS, pTW_USERINTERFACE, CAP_XFERCOUNT, DAT_CAPABILITY, DAT_EVENT,
    DAT_IDENTITY, DAT_USERINTERFACE, MSG_CLOSEDSREQ, MSG_DEVICEEVENT, MSG_ENABLEDS, MSG_GETDEFAULT,
    MSG_GETFIRST, MSG_OPENDS, MSG_PROCESSEVENT, MSG_SET, MSG_USERSELECT, MSG_XFERREADY,
    TWON_ONEVALUE, TWRC_ENDOFLIST, TWRC_NOTDSEVENT, TWTY_INT16, TWTY_INT32, TW_CAPABILITY,
    TW_EVENT, TW_ONEVALUE, TW_USERINTERFACE,
};

use windows::{
    core::BOOL,
    Win32::{
        Foundation::HWND,
        UI::WindowsAndMessaging::{DispatchMessageA, GetMessageA, TranslateMessage, MSG},
    },
};

type DsmEntryFn = unsafe extern "C" fn(
    p_origin: pTW_IDENTITY,
    p_dest: pTW_IDENTITY,
    dg: TW_UINT32,
    dat: TW_UINT16,
    msg: TW_UINT16,
    p_data: TW_MEMREF,
) -> TW_UINT16;

pub struct Twain {
    hwnd: Option<HWND>,
    _library: Box<Library>,
    func: Symbol<'static, DsmEntryFn>,
    app_id: TW_IDENTITY,
    source: Option<TW_IDENTITY>,
}

impl Twain {
    pub fn new(app_handle: &AppHandle) -> Result<Self> {
        let resource_path = app_handle
            .path()
            .resolve("resources", BaseDirectory::Resource)?;

        #[cfg(target_os = "windows")]
        let hwnd = Some(
            app_handle
                .get_webview_window("main")
                .ok_or(anyhow!("Failed to get webview main window"))?
                .hwnd()?,
        );

        #[cfg(not(target_os = "windows"))]
        let hwnd = None;

        #[cfg(target_os = "windows")]
        let dll_path = resource_path.join("TWAINDSM.dll");

        #[cfg(target_os = "macos")]
        let dll_path = resource_path.join("libtwaindsm.dylib");

        #[cfg(target_os = "linux")]
        let dll_path = resource_path.join("libtwaindsm.so");

        if !dll_path.exists() {
            return Err(anyhow!("TWAIN DSM not found at {}", dll_path.display()));
        }

        let library = Box::new(unsafe { Library::new(&dll_path) }?);

        let dsm_entry: Symbol<DsmEntryFn> = unsafe { library.get(b"DSM_Entry")? };
        let dsm_entry: Symbol<'static, DsmEntryFn> = unsafe { transmute(dsm_entry) };

        let manufacturer: [i8; 34] =
            b"NutraMate\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0".map(|c| c as i8);
        let version = app_handle.package_info().version.clone();

        let app_id = TW_IDENTITY {
            Id: 0,
            Version: TW_VERSION {
                MajorNum: version.major as u16,
                MinorNum: version.minor as u16,
                Language: TWLG_ENGLISH_CANADIAN as u16,
                Country: TWCY_CANADA as u16,
                Info: manufacturer,
            },
            ProtocolMajor: TWON_PROTOCOLMAJOR as u16,
            ProtocolMinor: TWON_PROTOCOLMINOR as u16,
            SupportedGroups: DG_CONTROL | DG_IMAGE,
            Manufacturer: manufacturer,
            ProductFamily: manufacturer,
            ProductName: manufacturer,
        };

        Ok(Twain {
            hwnd,
            _library: library,
            func: dsm_entry,
            app_id,
            source: None,
        })
    }

    fn dsm_entry(
        &mut self,
        p_dest: pTW_IDENTITY,
        dg: TW_UINT32,
        dat: TW_UINT16,
        msg: TW_UINT16,
        p_data: TW_MEMREF,
    ) -> TW_UINT16 {
        unsafe {
            (self.func)(
                &mut self.app_id as pTW_IDENTITY,
                p_dest,
                dg,
                dat,
                msg,
                p_data,
            )
        }
    }

    fn get_status(&mut self) -> Result<TW_UINT16> {
        let mut tw_status = TW_STATUS {
            ConditionCode: 0,
            __bindgen_anon_1: TW_STATUS__bindgen_ty_1 { Data: 0 },
        };
        let rc = self.dsm_entry(
            std::ptr::null_mut(),
            DG_CONTROL,
            DAT_STATUS as u16,
            MSG_GET as u16,
            &mut tw_status as pTW_STATUS as TW_MEMREF,
        );

        if (rc as u32) != TWRC_SUCCESS {
            return Err(anyhow!("Failed to get TWAIN status"));
        }

        Ok(tw_status.ConditionCode)
    }

    fn open_dsm(&mut self) -> Result<()> {
        let rc = self.dsm_entry(
            std::ptr::null_mut(),
            DG_CONTROL,
            DAT_PARENT as u16,
            MSG_OPENDSM as u16,
            match self.hwnd {
                Some(hwnd) => &hwnd.0 as *const _ as TW_MEMREF,
                None => std::ptr::null_mut(),
            },
        ) as u32;
        if rc == TWRC_SUCCESS {
            return Ok(());
        }
        log::error!(
            "Failed to open DSM. Return code: {}, status: {}",
            rc,
            self.get_status()?
        );
        Err(anyhow!("Unable to open TWAIN Data Source Manager"))
    }

    fn select_default_source(&mut self, source: &mut TW_IDENTITY) -> Result<()> {
        let rc = self.dsm_entry(
            std::ptr::null_mut(),
            DG_CONTROL,
            DAT_IDENTITY as u16,
            MSG_GETDEFAULT as u16,
            source as pTW_IDENTITY as TW_MEMREF,
        ) as u32;
        if rc == TWRC_SUCCESS {
            return Ok(());
        }
        if (rc as u32) == TWRC_ENDOFLIST {
            return Err(anyhow!("Could not find a connected scanner"));
        }

        log::error!(
            "Failed to get the default source. Return code: {}, status: {}",
            rc,
            self.get_status()?
        );
        Err(anyhow!(
            "Failed to get the default source due to an unknown error"
        ))
    }

    fn open_source(&mut self, mut source: TW_IDENTITY) -> Result<()> {
        if self.source.is_some() {
            log::error!("Source is already open");
            return Err(anyhow!("Something went wrong on our end"));
        }

        let rc = self.dsm_entry(
            std::ptr::null_mut(),
            DG_CONTROL,
            DAT_IDENTITY as u16,
            MSG_OPENDS as u16,
            &mut source as pTW_IDENTITY as TW_MEMREF,
        ) as u32;
        if rc == TWRC_SUCCESS {
            self.source = Some(source);
            return Ok(());
        }
        log::error!(
            "Failed to open source. Return code: {}, status: {}",
            rc,
            self.get_status()?
        );
        Err(anyhow!(
            "Something went wrong while connecting to the scanner"
        ))
    }
    fn set_capabilities(&mut self) -> Result<()> {
        if self.source.is_none() {
            log::error!("Cannot set capabilities before opening a source");
            return Err(anyhow!("Something went wrong on our end"));
        }

        let container = TW_ONEVALUE {
            ItemType: TWTY_INT16 as u16,
            Item: 1,
        };

        let mut capability = TW_CAPABILITY {
            Cap: CAP_XFERCOUNT as u16,
            ConType: TWON_ONEVALUE as u16,
            hContainer: &container as *const _ as TW_MEMREF,
        };

        let rc = self.dsm_entry(
            &mut self.source.unwrap() as pTW_IDENTITY,
            DG_CONTROL,
            DAT_CAPABILITY as u16,
            MSG_SET as u16,
            &mut capability as pTW_CAPABILITY as TW_MEMREF,
        ) as u32;
        if rc == TWRC_SUCCESS {
            return Ok(());
        }
        log::error!(
            "Failed to set capabilities. Return code: {}, status: {}",
            rc,
            self.get_status()?
        );
        Err(anyhow!(
            "Something went wrong while configuring the scanner"
        ))
    }

    fn enable_source(&mut self) -> Result<()> {
        if self.source.is_none() {
            log::error!("Cannot enable source before opening a source");
            return Err(anyhow!("Something went wrong on our end"));
        }

        let mut user_interface = TW_USERINTERFACE {
            ShowUI: 0,
            ModalUI: 0,
            hParent: match self.hwnd {
                Some(hwnd) => &hwnd.0 as *const _ as TW_MEMREF,
                None => std::ptr::null_mut(),
            },
        };

        let rc = self.dsm_entry(
            &mut self.source.unwrap() as pTW_IDENTITY,
            DG_CONTROL,
            DAT_USERINTERFACE as u16,
            MSG_ENABLEDS as u16,
            &mut user_interface as pTW_USERINTERFACE as TW_MEMREF,
        ) as u32;

        if rc == TWRC_SUCCESS {
            return Ok(());
        }
        log::error!(
            "Failed to enable source. Return code: {}, status: {}",
            rc,
            self.get_status()?
        );
        Err(anyhow!("Something went wrong while enabling the scanner"))
    }

    fn receive_messages(&mut self) -> Result<()> {
        let mut message = MSG::default();
        loop {
            unsafe {
                let result = GetMessageA(&mut message, self.hwnd, 0, 0);
                if result == BOOL::from(false) {
                    // WM_QUIT
                    break;
                } else if result.0 == -1 {
                    return Err(anyhow!("GetMessageA failed"));
                }
                if !self.process_twain_message(&message)? {
                    // The message wasn't for twain. So process it normally
                    TranslateMessage(&message);
                    DispatchMessageA(&message);
                }
            }
        }

        Ok(())
    }

    fn process_twain_message(&mut self, msg: &MSG) -> Result<bool> {
        if self.source.is_none() {
            return Err(anyhow!("Something went wrong on our end"));
        }

        let mut twain_msg = TW_EVENT {
            pEvent: msg as *const _ as TW_MEMREF,
            TWMessage: 0,
        };

        let rc = self.dsm_entry(
            &mut self.source.unwrap() as pTW_IDENTITY,
            DG_CONTROL,
            DAT_EVENT as u16,
            MSG_PROCESSEVENT as u16,
            &mut twain_msg as *mut _ as TW_MEMREF,
        ) as u32;

        match rc {
            TWRC_DSEVENT => {
                log::info!("Received twain message: {}", twain_msg.TWMessage);

                match twain_msg.TWMessage as u32 {
                    MSG_XFERREADY => {}
                    MSG_CLOSEDSREQ => {}
                    MSG_CLOSEDSOK => {}
                    MSG_DEVICEEVENT => {}
                    _ => {}
                }
                Ok(true)
            }
            TWRC_NOTDSEVENT => Ok(false),
            _ => {
                log::error!(
                    "Failed to process twain message. Return code: {}, status: {}",
                    rc,
                    self.get_status()?
                );
                Err(anyhow!(
                    "Something went wrong while receiving messages from the scanner"
                ))
            }
        }
    }
}

#[tauri::command]
pub fn scan_images(app_handle: AppHandle) -> Result<String, String> {
    let mut twain = Twain::new(&app_handle).map_err(|e| e.to_string())?;

    twain.open_dsm().unwrap();
    let mut source = TW_IDENTITY {
        Id: 0,
        Version: TW_VERSION {
            MajorNum: 0,
            MinorNum: 0,
            Language: 0,
            Country: 0,
            Info: [0; 34],
        },
        ProtocolMajor: 0,
        ProtocolMinor: 0,
        SupportedGroups: 0,
        Manufacturer: [0; 34],
        ProductFamily: [0; 34],
        ProductName: [0; 34],
    };
    twain.select_default_source(&mut source).unwrap();
    twain.open_source(source).unwrap();
    twain.set_capabilities().unwrap();
    twain.enable_source().unwrap();

    Ok("".to_string())
}
