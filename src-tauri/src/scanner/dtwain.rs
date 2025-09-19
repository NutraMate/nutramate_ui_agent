#![allow(non_camel_case_types)]

use std::os::raw::c_void;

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
pub const DTWAIN_CP_NONE: LONG = 0;
pub const DTWAIN_CP_PACKBITS: LONG = 1;
pub const DTWAIN_CP_GROUP31D: LONG = 2;
pub const DTWAIN_CP_GROUP31DEOL: LONG = 3;
pub const DTWAIN_CP_GROUP32D: LONG = 4;
pub const DTWAIN_CP_GROUP4: LONG = 5;
pub const DTWAIN_CP_JPEG: LONG = 6;
pub const DTWAIN_CP_LZW: LONG = 7;
pub const DTWAIN_CP_JBIG: LONG = 8;
pub const DTWAIN_CP_PNG: LONG = 9;
pub const DTWAIN_CP_RLE4: LONG = 10;
pub const DTWAIN_CP_RLE8: LONG = 11;
pub const DTWAIN_CP_BITFIELDS: LONG = 12;

// DTWAIN Pixel Types - https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAINPixelTypeConstants.html
pub const DTWAIN_PT_BW: LONG = 0; // Black and White
pub const DTWAIN_PT_GRAY: LONG = 1; // Gray
pub const DTWAIN_PT_RGB: LONG = 2; // Red-Green-Blue
pub const DTWAIN_PT_PALETTE: LONG = 3; // Use Color Palette
pub const DTWAIN_PT_CMY: LONG = 4; // CMY Data
pub const DTWAIN_PT_CMYK: LONG = 5; // CMYK Data
pub const DTWAIN_PT_YUV: LONG = 6; // YUV Data
pub const DTWAIN_PT_YUVK: LONG = 7; // YUVK Data
pub const DTWAIN_PT_CIEXYZ: LONG = 8; // CIE XYZ Data
pub const DTWAIN_PT_DEFAULT: LONG = 1000; // Source's default

pub const DTWAIN_CURRENT: LONG = -2;
pub const DTWAIN_DEFAULT: LONG = -1;

// Error codes
pub const DTWAIN_NO_ERROR: LONG = 1;

// DTWAIN Special Failure codes
pub const DTWAIN_FAILURE1: LONG = -1;
pub const DTWAIN_FAILURE2: LONG = -2;

// DTWAIN Notification Codes - https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAINNotificationCodes.html
pub const DTWAIN_TN_ACQUIREDONE: LONG = 1000;
pub const DTWAIN_TN_ACQUIREFAILED: LONG = 1001;
pub const DTWAIN_TN_ACQUIRECANCELLED: LONG = 1002;

// DTWAIN File Acquire Flags - https://github.com/dynarithmic/twain_library_source/blob/69530e428a0d031ec2516fe4eda3c36493f9cc77/source/h/dtwaindefs.h#L140
pub const DTWAIN_USENATIVE: LONG = 1;
pub const DTWAIN_USEBUFFERED: LONG = 2;
pub const DTWAIN_USECOMPRESSION: LONG = 4;
pub const DTWAIN_USEMEMFILE: LONG = 8;
pub const DTWAIN_USENAME: LONG = 16;
pub const DTWAIN_USEPROMPT: LONG = 32;
pub const DTWAIN_USELONGNAME: LONG = 64;
pub const DTWAIN_USESOURCEMODE: LONG = 128;
pub const DTWAIN_USELIST: LONG = 256;
pub const DTWAIN_CREATE_DIRECTORY: LONG = 512;

// DTWAIN Transfer Codes - https://github.com/dynarithmic/twain_library_source/blob/69530e428a0d031ec2516fe4eda3c36493f9cc77/source/h/dtwaindefs.h#L278
pub const DTWAIN_ACQUIREALL: LONG = -1;

// DTWAIN File Transfer Codes - https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAINFileTransferConstants.html
pub const DTWAIN_BMP: LONG = 100;
pub const DTWAIN_JPEG: LONG = 200;

// DTWAIN Array Types - https://github.com/dynarithmic/twain_library_source/blob/69530e428a0d031ec2516fe4eda3c36493f9cc77/source/h/dtwaindefs.h#L153
pub const DTWAIN_ARRAYANY: LONG = 1;
pub const DTWAIN_ARRAYLONG: LONG = 2;
pub const DTWAIN_ARRAYFLOAT: LONG = 3;
pub const DTWAIN_ARRAYHANDLE: LONG = 4;
pub const DTWAIN_ARRAYSOURCE: LONG = 5;
pub const DTWAIN_ARRAYSTRING: LONG = 6;
pub const DTWAIN_ARRAYFRAME: LONG = 7;

// DTWAIN Log Flags - https://github.com/dynarithmic/twain_library_source/blob/69530e428a0d031ec2516fe4eda3c36493f9cc77/source/h/dtwaindefs.h#L1210
pub const DTWAIN_LOG_DECODE_SOURCE: LONG = 0x00000001;
pub const DTWAIN_LOG_DECODE_DEST: LONG = 0x00000002;
pub const DTWAIN_LOG_DECODE_TWMEMREF: LONG = 0x00000004;
pub const DTWAIN_LOG_DECODE_TWEVENT: LONG = 0x00000008;
pub const DTWAIN_LOG_CALLSTACK: LONG = 0x00000010;
pub const DTWAIN_LOG_ISTWAINMSG: LONG = 0x00000020;
pub const DTWAIN_LOG_INITFAILURE: LONG = 0x00000040;
pub const DTWAIN_LOG_LOWLEVELTWAIN: LONG = 0x00000080;
pub const DTWAIN_LOG_DECODE_BITMAP: LONG = 0x00000100;
pub const DTWAIN_LOG_NOTIFICATIONS: LONG = 0x00000200;
pub const DTWAIN_LOG_MISCELLANEOUS: LONG = 0x00000400;
pub const DTWAIN_LOG_DTWAINERRORS: LONG = 0x00000800;
pub const DTWAIN_LOG_ALL: LONG = DTWAIN_LOG_DECODE_SOURCE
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

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_EnumSources.html
    pub fn DTWAIN_EnumSources(array: LPDTWAIN_ARRAY) -> DTWAIN_BOOL;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_GetSourceProductName.html
    pub fn DTWAIN_GetSourceProductName(
        source: DTWAIN_SOURCE,
        buffer: LPTSTR,
        max_len: LONG,
    ) -> LONG;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_SelectSource.html
    pub fn DTWAIN_SelectSource() -> DTWAIN_SOURCE;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_SelectSourceByName.html
    pub fn DTWAIN_SelectSourceByName(name: LPCTSTR) -> DTWAIN_SOURCE;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_SetCompressionType.html
    pub fn DTWAIN_SetCompressionType(
        source: DTWAIN_SOURCE,
        compression: LONG,
        set_current: DTWAIN_BOOL,
    ) -> DTWAIN_BOOL;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_SetPixelType.html
    pub fn DTWAIN_SetPixelType(
        source: DTWAIN_SOURCE,
        pixel_type: LONG,
        bit_depth: LONG,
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
    pub fn DTWAIN_GetErrorString(err_num: LONG, buffer: LPTSTR, max_len: LONG) -> LONG;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_ArrayCreate.html
    pub fn DTWAIN_ArrayCreate(array_type: LONG, initial_size: LONG) -> DTWAIN_ARRAY;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_ArrayGetCount.html
    pub fn DTWAIN_ArrayGetCount(array: DTWAIN_ARRAY) -> LONG;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_ArrayGetAt.html
    pub fn DTWAIN_ArrayGetAt(array: DTWAIN_ARRAY, index: LONG, value: LPVOID) -> DTWAIN_BOOL;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_ArrayDestroy.html
    pub fn DTWAIN_ArrayDestroy(arr: DTWAIN_ARRAY) -> DTWAIN_BOOL;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_DestroyAcquisitionArray.html
    pub fn DTWAIN_DestroyAcquisitionArray(
        acquisition_array: DTWAIN_ARRAY,
        delete_image_data: DTWAIN_BOOL,
    ) -> DTWAIN_BOOL;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_EnableDuplex.html
    pub fn DTWAIN_EnableDuplex(source: DTWAIN_SOURCE, enable: DTWAIN_BOOL) -> DTWAIN_BOOL;
}
