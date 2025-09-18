#![allow(non_camel_case_types)]

use std::{
    ffi::c_uint,
    os::raw::{c_char, c_int, c_void},
};

use windows::core::{PCWSTR, PWSTR};

// Documentation: https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DynarithmicTWAINLibraryOverview.html
// Definitions: https://github.com/dynarithmic/twain_library_source/blob/main/source/h/dtwaindefs.h

// Standard windows types
pub type DWORD = u32;
pub type HANDLE = *mut c_void;
pub type LONG = i32;
pub type LPLONG = *mut LONG;
pub type LPDWORD = *mut DWORD;
pub type LPCTSTR = PCWSTR;
pub type LPTSTR = PWSTR;

// DTWAIN types - https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAINDataTypes.html
pub type DTWAIN_BOOL = u32;
pub type DTWAIN_FLOAT = f64;
pub type DTWAIN_LONG64 = i64;
pub type DTWAIN_LONGSTRING = [u8; 1024];
pub type DTWAIN_HANDLE = *const c_void;
pub type DTWAIN_SOURCE = *mut c_void;
pub type DTWAIN_ARRAY = *mut c_void;
pub type LPDTWAIN_ARRAY = *mut DTWAIN_ARRAY;
pub type LPDTWAIN_FLOAT = *mut DTWAIN_FLOAT;
pub type LPVOID = *mut c_void;

// DTWAIN constants - https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAINConstants.html
pub const DTWAIN_TRUE: DTWAIN_BOOL = 1;
pub const DTWAIN_FALSE: DTWAIN_BOOL = 0;

// DTWAIN Compression Constants - https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAINCompressionConstants.html
pub const DTWAIN_CP_NONE: c_int = 0;
pub const DTWAIN_CP_PACKBITS: c_int = 1;
pub const DTWAIN_CP_GROUP31D: c_int = 2;
pub const DTWAIN_CP_GROUP31DEOL: c_int = 3;
pub const DTWAIN_CP_GROUP32D: c_int = 4;
pub const DTWAIN_CP_GROUP4: c_int = 5;
pub const DTWAIN_CP_JPEG: c_int = 6;
pub const DTWAIN_CP_LZW: c_int = 7;
pub const DTWAIN_CP_JBIG: c_int = 8;
pub const DTWAIN_CP_PNG: c_int = 9;
pub const DTWAIN_CP_RLE4: c_int = 10;
pub const DTWAIN_CP_RLE8: c_int = 11;
pub const DTWAIN_CP_BITFIELDS: c_int = 12;

// DTWAIN Pixel Types - https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAINPixelTypeConstants.html
pub const DTWAIN_PT_BW: c_int = 0; // Black and White
pub const DTWAIN_PT_GRAY: c_int = 1; // Gray
pub const DTWAIN_PT_RGB: c_int = 2; // Red-Green-Blue
pub const DTWAIN_PT_PALETTE: c_int = 3; // Use Color Palette
pub const DTWAIN_PT_CMY: c_int = 4; // CMY Data
pub const DTWAIN_PT_CMYK: c_int = 5; // CMYK Data
pub const DTWAIN_PT_YUV: c_int = 6; // YUV Data
pub const DTWAIN_PT_YUVK: c_int = 7; // YUVK Data
pub const DTWAIN_PT_CIEXYZ: c_int = 8; // CIE XYZ Data
pub const DTWAIN_PT_DEFAULT: c_int = 1000; // Source's default

// Error codes
pub const DTWAIN_NO_ERROR: c_int = 1;

// DTWAIN Special Failure codes
pub const DTWAIN_FAILURE1: c_int = -1;
pub const DTWAIN_FAILURE2: c_int = -2;

// DTWAIN Notification Codes - https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAINNotificationCodes.html
pub const DTWAIN_TN_ACQUIREDONE: c_int = 1000;
pub const DTWAIN_TN_ACQUIREFAILED: c_int = 1001;
pub const DTWAIN_TN_ACQUIRECANCELLED: c_int = 1002;

// DTWAIN File Acquire Flags - https://github.com/dynarithmic/twain_library_source/blob/69530e428a0d031ec2516fe4eda3c36493f9cc77/source/h/dtwaindefs.h#L140
pub const DTWAIN_USENATIVE: c_int = 1;
pub const DTWAIN_USEBUFFERED: c_int = 2;
pub const DTWAIN_USECOMPRESSION: c_int = 4;
pub const DTWAIN_USEMEMFILE: c_int = 8;
pub const DTWAIN_USENAME: c_int = 16;
pub const DTWAIN_USEPROMPT: c_int = 32;
pub const DTWAIN_USELONGNAME: c_int = 64;
pub const DTWAIN_USESOURCEMODE: c_int = 128;
pub const DTWAIN_USELIST: c_int = 256;
pub const DTWAIN_CREATE_DIRECTORY: c_int = 512;

// DTWAIN Transfer Codes - https://github.com/dynarithmic/twain_library_source/blob/69530e428a0d031ec2516fe4eda3c36493f9cc77/source/h/dtwaindefs.h#L278
pub const DTWAIN_ACQUIREALL: c_int = -1;

// DTWAIN File Transfer Codes - https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAINFileTransferConstants.html
pub const DTWAIN_BMP: c_int = 100;
pub const DTWAIN_JPEG: c_int = 200;

// DTWAIN Log Flags - https://github.com/dynarithmic/twain_library_source/blob/69530e428a0d031ec2516fe4eda3c36493f9cc77/source/h/dtwaindefs.h#L1210
pub const DTWAIN_LOG_DECODE_SOURCE: c_uint = 0x00000001;
pub const DTWAIN_LOG_DECODE_DEST: c_uint = 0x00000002;
pub const DTWAIN_LOG_DECODE_TWMEMREF: c_uint = 0x00000004;
pub const DTWAIN_LOG_DECODE_TWEVENT: c_uint = 0x00000008;
pub const DTWAIN_LOG_CALLSTACK: c_uint = 0x00000010;
pub const DTWAIN_LOG_ISTWAINMSG: c_uint = 0x00000020;
pub const DTWAIN_LOG_INITFAILURE: c_uint = 0x00000040;
pub const DTWAIN_LOG_LOWLEVELTWAIN: c_uint = 0x00000080;
pub const DTWAIN_LOG_DECODE_BITMAP: c_uint = 0x00000100;
pub const DTWAIN_LOG_NOTIFICATIONS: c_uint = 0x00000200;
pub const DTWAIN_LOG_MISCELLANEOUS: c_uint = 0x00000400;
pub const DTWAIN_LOG_DTWAINERRORS: c_uint = 0x00000800;
pub const DTWAIN_LOG_ALL: c_uint = DTWAIN_LOG_DECODE_SOURCE
    | DTWAIN_LOG_DECODE_DEST
    | DTWAIN_LOG_DECODE_TWMEMREF
    | DTWAIN_LOG_DECODE_TWEVENT
    | DTWAIN_LOG_CALLSTACK
    | DTWAIN_LOG_ISTWAINMSG
    | DTWAIN_LOG_INITFAILURE
    | DTWAIN_LOG_LOWLEVELTWAIN
    | DTWAIN_LOG_DECODE_BITMAP
    | DTWAIN_LOG_NOTIFICATIONS
    | DTWAIN_LOG_MISCELLANEOUS
    | DTWAIN_LOG_DTWAINERRORS;

#[link(name = "dtwain64u")]
extern "C" {
    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_SysInitialize.html
    pub fn DTWAIN_SysInitialize() -> LONG;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_SysDestroy.html
    pub fn DTWAIN_SysDestroy() -> DTWAIN_BOOL;

    pub fn DTWAIN_SelectSource() -> DTWAIN_SOURCE;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_SetCompressionType.html
    pub fn DTWAIN_SetCompressionType(
        source: DTWAIN_SOURCE,
        compression: LONG,
        set_current: DTWAIN_BOOL,
    ) -> DTWAIN_BOOL;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_AcquireFile.html
    pub fn DTWAIN_AcquireFile(
        source: DTWAIN_SOURCE,
        file_names: LPCTSTR,
        file_type: LONG,
        file_control_flag: LONG,
        pixel_type: LONG,
        num_pages: LONG,
        show_ui: DTWAIN_BOOL,
        close_source: DTWAIN_BOOL,
        status: LPLONG,
    ) -> DTWAIN_BOOL;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_AcquireBuffered1.html
    pub fn DTWAIN_AcquireBuffered(
        source: DTWAIN_SOURCE,
        pixel_type: LONG,
        num_pages: LONG,
        show_ui: DTWAIN_BOOL,
        close_source: DTWAIN_BOOL,
        status: LPLONG,
    ) -> DTWAIN_ARRAY;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_GetSourceProductName.html
    pub fn DTWAIN_AcquireNative(
        source: DTWAIN_SOURCE,
        pixel_type: LONG,
        num_pages: LONG,
        show_ui: DTWAIN_BOOL,
        close_source: DTWAIN_BOOL,
        status: LPLONG,
    ) -> DTWAIN_ARRAY;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_GetNumAcquiredImages.html
    pub fn DTWAIN_GetNumAcquiredImages(acq_array: DTWAIN_ARRAY, acquire_num: LONG) -> LONG;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_GetAcquiredImage.html
    pub fn DTWAIN_GetAcquiredImage(
        acquisition_array: DTWAIN_ARRAY,
        which_acquire: LONG,
        which_image: LONG,
    ) -> HANDLE;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_SetTwainLog.html
    pub fn DTWAIN_SetTwainLog(log_flags: DWORD, ipsz_file: LPCTSTR) -> DTWAIN_BOOL;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_GetSourceProductName.html
    pub fn DTWAIN_GetLastError() -> LONG;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_GetSourceProductName.html
    pub fn DTWAIN_GetErrorString(err_num: LONG, sz_buffer: LPTSTR, max_len: LONG) -> LONG;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_DestroyAcquisitionArray.html
    pub fn DTWAIN_DestroyAcquisitionArray(
        acquisition_array: DTWAIN_ARRAY,
        delete_image_data: DTWAIN_BOOL,
    ) -> DTWAIN_BOOL;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_ArrayGetCount.html
    pub fn DTWAIN_ArrayGetCount(array: DTWAIN_ARRAY) -> LONG;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_ArrayDestroy.html
    pub fn DTWAIN_ArrayDestroy(arr: DTWAIN_ARRAY) -> DTWAIN_BOOL;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_GetSourceProductName.html
    pub fn DTWAIN_GetSourceProductName(
        source: DTWAIN_SOURCE,
        product_name: *mut c_char,
        max_size: LONG,
    ) -> LONG;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_EnableDuplex.html
    pub fn DTWAIN_EnableDuplex(source: DTWAIN_SOURCE, enable: DTWAIN_BOOL) -> DTWAIN_BOOL;
}
