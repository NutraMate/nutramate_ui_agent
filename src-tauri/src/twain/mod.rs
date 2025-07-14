mod twain_windows;

use anyhow::{anyhow, Result};
use libloading::{Library, Symbol};
use std::mem::transmute;
use tauri::{path::BaseDirectory, AppHandle, Manager, WebviewWindow};
use twain_windows::{
    pTW_IDENTITY, TW_STATUS__bindgen_ty_1, DAT_PARENT, DAT_STATUS, DG_CONTROL, DG_IMAGE, MSG_GET,
    MSG_OPENDSM, TWCY_CANADA, TWLG_ENGLISH_CANADIAN, TWON_PROTOCOLMAJOR, TWON_PROTOCOLMINOR,
    TWRC_SUCCESS, TW_IDENTITY, TW_MEMREF, TW_STATUS, TW_UINT16, TW_UINT32, TW_VERSION,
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
    _library: Box<Library>,
    func: Symbol<'static, DsmEntryFn>,
    app_id: Box<TW_IDENTITY>,
}

impl Twain {
    pub fn new(app_handle: &AppHandle) -> Result<Self> {
        let resource_path = app_handle
            .path()
            .resolve("resources", BaseDirectory::Resource)?;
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

        let app_id = Box::new(TW_IDENTITY {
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
        });

        Ok(Twain {
            _library: library,
            func: dsm_entry,
            app_id,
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
                self.app_id.as_mut() as pTW_IDENTITY,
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
            &mut tw_status as *mut TW_STATUS as TW_MEMREF,
        );

        if (rc as u32) != TWRC_SUCCESS {
            return Err(anyhow!("Failed to get TWAIN status"));
        }

        Ok(tw_status.ConditionCode)
    }

    fn open_dsm(&mut self) -> Result<TW_UINT16> {
        let rc = self.dsm_entry(
            std::ptr::null_mut(),
            DG_CONTROL,
            DAT_PARENT as u16,
            MSG_OPENDSM as u16,
            std::ptr::null_mut() as TW_MEMREF,
        );
        if (rc as u32) != TWRC_SUCCESS {
            return self.get_status();
        }

        Ok(rc)
    }
}

#[tauri::command]
pub fn scan_images(app_handle: AppHandle) -> Result<String, String> {
    let mut twain = Twain::new(&app_handle).map_err(|e| e.to_string())?;

    let rc = twain.open_dsm().map_err(|e| e.to_string()).unwrap();
    println!("{}", rc);
    Ok("".to_string())
}
