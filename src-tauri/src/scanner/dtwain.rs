#![allow(non_camel_case_types)]

use std::os::raw::{c_char, c_int, c_void};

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

#[link(name = "dtwain64u")]
extern "C" {
    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_SysInitialize.html
    pub fn DTWAIN_SysInitialize() -> DTWAIN_HANDLE;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_SysDestroy.html
    pub fn DTWAIN_SysDestroy() -> DTWAIN_BOOL;

    pub fn DTWAIN_SelectSource() -> DTWAIN_SOURCE;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_SetCompressionType.html
    pub fn DTWAIN_SetCompressionType(
        source: DTWAIN_SOURCE,
        compression: LONG,
        set_current: DTWAIN_BOOL,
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

    pub fn DTWAIN_GetLastError() -> LONG;
    pub fn DTWAIN_GetErrorString(err_num: LONG, sz_buffer: LPTSTR, max_len: LONG) -> LONG;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_DestroyAcquisitionArray.html
    pub fn DTWAIN_DestroyAcquisitionArray(
        acquisition_array: DTWAIN_ARRAY,
        delete_image_data: DTWAIN_BOOL,
    ) -> DTWAIN_BOOL;

    /// https://www.dynarithmic.com/onlinehelp/dtwain/newversion/DTWAIN_ArrayGetCount.html
    pub fn DTWAIN_ArrayGetCount(array: DTWAIN_ARRAY) -> LONG;

    pub fn DTWAIN_ArrayDestroy(arr: DTWAIN_ARRAY) -> DTWAIN_BOOL;
    pub fn DTWAIN_GetSourceProductName(
        source: DTWAIN_SOURCE,
        product_name: *mut c_char,
        max_size: LONG,
    ) -> LONG;
}
