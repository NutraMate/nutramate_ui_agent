#![allow(non_camel_case_types)]

use std::os::raw::{c_char, c_int, c_void};

use windows::core::{PCWSTR, PWSTR};

// Documentation: https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DynarithmicTWAINLibraryOverview.html
// Definitions: https://github.com/dynarithmic/twain_library_source/blob/main/source/h/dtwaindefs.h

// Standard windows types
pub type LONG = i32;
pub type LPLONG = *mut LONG;
pub type LPCTSTR = PCWSTR;
pub type LPTSTR = PWSTR;

// DTWAIN types
pub type DTWAIN_HANDLE = *const c_void;
pub type DTWAIN_SOURCE = *mut c_void;
pub type DTWAIN_ARRAY = *mut c_void;
pub type DTWAIN_BOOL = LONG;

// DTWAIN constants
pub const DTWAIN_TRUE: c_int = 1;
pub const DTWAIN_FALSE: c_int = 0;

pub const DTWAIN_FF_TIFF: c_int = 0;
pub const DTWAIN_FF_PICT: c_int = 1;
pub const DTWAIN_FF_BMP: c_int = 2;
pub const DTWAIN_FF_XBM: c_int = 3;
pub const DTWAIN_FF_JFIF: c_int = 4;
pub const DTWAIN_FF_FPX: c_int = 5;
pub const DTWAIN_FF_TIFFMULTI: c_int = 6;
pub const DTWAIN_FF_PNG: c_int = 7;
pub const DTWAIN_FF_SPIFF: c_int = 8;
pub const DTWAIN_FF_EXIF: c_int = 9;
pub const DTWAIN_FF_PDF: c_int = 10;
pub const DTWAIN_FF_JP2: c_int = 11;
pub const DTWAIN_FF_JPX: c_int = 13;
pub const DTWAIN_FF_DEJAVU: c_int = 14;
pub const DTWAIN_FF_PDFA: c_int = 15;
pub const DTWAIN_FF_PDFA2: c_int = 16;
pub const DTWAIN_FF_PDFRASTER: c_int = 17;

// Twain Pixel Types
pub const DTWAIN_PIXEL_BW: c_int = 0;
pub const DTWAIN_PIXEL_GRAY: c_int = 1;
pub const DTWAIN_PIXEL_RGB: c_int = 2;
pub const DTWAIN_PIXEL_PALETTE: c_int = 3;
pub const DTWAIN_PIXEL_CMY: c_int = 4;
pub const DTWAIN_PIXEL_CMYK: c_int = 5;
pub const DTWAIN_PIXEL_YUV: c_int = 6;
pub const DTWAIN_PIXEL_YUVK: c_int = 7;
pub const DTWAIN_PIXEL_CIEXYZ: c_int = 8;
pub const DTWAIN_PIXEL_LAB: c_int = 9;
pub const DTWAIN_PIXEL_SRGB: c_int = 10;
pub const DTWAIN_PIXEL_SCRGB: c_int = 11;
pub const DTWAIN_PIXEL_INFRARED: c_int = 16;
pub const DTWAIN_PIXEL_DEFAULT: c_int = 1000;

// Error codes
pub const DTWAIN_NO_ERROR: c_int = 1;

#[link(name = "dtwain64u")]
extern "C" {
    pub fn DTWAIN_SysInitialize() -> DTWAIN_HANDLE;
    pub fn DTWAIN_SysDestroy() -> c_int;
    pub fn DTWAIN_SetDSMSearchOrderEx(
        search_order: LPCTSTR,
        user_directory: LPCTSTR,
    ) -> DTWAIN_BOOL;
    pub fn DTWAIN_SelectSource() -> DTWAIN_SOURCE;
    pub fn DTWAIN_OpenSource(source: DTWAIN_SOURCE) -> DTWAIN_BOOL;
    pub fn DTWAIN_CloseSource(source: DTWAIN_SOURCE) -> DTWAIN_BOOL;
    pub fn DTWAIN_IsSourceOpen(source: DTWAIN_SOURCE) -> DTWAIN_BOOL;
    pub fn DTWAIN_AcquireFile(
        source: DTWAIN_SOURCE,
        filename: LPCTSTR,
        filetype: LONG,
        fileflags: LONG,
        pixeltype: LONG,
        maxpages: LONG,
        show_ui: DTWAIN_BOOL,
        close_source: DTWAIN_BOOL,
        status: LPLONG,
    ) -> DTWAIN_ARRAY;
    pub fn DTWAIN_GetLastError() -> LONG;
    pub fn DTWAIN_GetErrorString(err_num: LONG, sz_buffer: LPTSTR, max_len: LONG) -> LONG;
    pub fn DTWAIN_ArrayDestroy(arr: DTWAIN_ARRAY) -> DTWAIN_BOOL;
    pub fn DTWAIN_GetSourceProductName(
        source: DTWAIN_SOURCE,
        product_name: *mut c_char,
        max_size: LONG,
    ) -> LONG;
}
