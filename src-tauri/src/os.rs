use serde::Serialize;
use winver::WindowsVersion;

#[derive(Serialize)]
pub struct Version {
    major: u32,
    minor: u32,
}

/// Returns the detected Windows version as a tuple of `(major, minor)`.
///
/// Returns an error if the version cannot be detected.
///
/// Note: If the major version is 10 and the build number is 22000 or greater, this function will return 11 as the major version.
#[tauri::command]
pub fn detect_windows_version() -> Result<Version, String> {
    let version =
        WindowsVersion::detect().ok_or("No more available fallbacks to detect windows version")?;

    let major = if version.major == 10 && version.build >= 22000 {
        11
    } else {
        version.major
    };

    Ok(Version {
        major,
        minor: version.minor,
    })
}
