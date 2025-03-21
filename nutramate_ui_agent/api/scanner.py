"""pip install pywin32 pytwain-2.3.0
------------------------------
Alternative: pip install twain-2.4-py3-none-any.whl -- Not recommended.

Three methods:
1. WIA (Preferred for Windows scanners)

2. TWAIN (For legacy/non-WIA scanners)
https://sourceforge.net/projects/twain-dsm/files/TWAIN%20DSM%202%20Windows%2032%2B64/twaindsm-2.3.0.win.bin.zip/download
Copy twaindsm.dll file to the C:\Windows\System32\ for 64 bit system.
Run 'regsvr32 C:\Windows\System32\twaindsm.dll'
Restart system.

3. Utility-based automation (For proprietary drivers like Canon IJ Scan Utility, HP Scan, etc.)
"""

import os
import winreg  # For Windows Registry access
import win32com.client  # For printers & scanners
import subprocess
import sys
import time
import twain as pytwain


class ScannerManager:
    def __init__(self):
        self.scanner = None
        self.scanner_type = None  # 'WIA', 'TWAIN', or 'UTILITY'

    def detect_scanner(self):
        """Detect scanner using WIA, TWAIN, or dynamic utility search."""
        if self.detect_wia_scanner():
            self.scanner_type = "WIA"
            return True
        elif self.detect_twain_scanner():
            self.scanner_type = "TWAIN"
            return True
        elif self.detect_dynamic_utility_scanner():
            self.scanner_type = "UTILITY"
            return True
        else:
            print("No scanner detected. Please ensure the scanner is connected.")
            return False

    ### ---------------------------
    ### 1. WIA Scanner Detection
    ### ---------------------------
    def detect_wia_scanner(self):
        """Try detecting scanners via WIA (Windows Imaging API)"""
        try:
            wia = win32com.client.Dispatch("WIA.DeviceManager")
            scanners = [
                device
                for device in wia.DeviceInfos
                if "Scanner" in device.Properties(1).Value
            ]

            if scanners:
                self.scanner = scanners[0].Connect()
                print(f"WIA Scanner detected: {self.scanner.Properties(1).Value}")
                return True
            return False
        except Exception as e:
            print("WIA Scanner detection failed:", e)
            return False

    ### ---------------------------
    ### 2. TWAIN Scanner Detection
    ### ---------------------------
    def detect_twain_scanner(self):
        """Try detecting scanners using PyTWAIN drivers"""
        try:
            manager = pytwain.SourceManager()
            sources = manager.get_sources()

            if sources:
                print(f"TWAIN Scanner detected: {sources[0].names}")
                return True
            else:
                print("No TWAIN scanner found.")
                return False
        except Exception as e:
            print("TWAIN Scanner detection failed:", e)
            return False

    ### ------------------------------------
    ### 3. Dynamic Utility Scanner Detection
    ### ------------------------------------
    def detect_dynamic_utility_scanner(self):
        """Search for scanner utilities via registry and file system."""
        utility_executables = [
            "SCANUTILITY.exe",
            "HPScan.exe",
            "EpsonScan2.exe",
            "ScanSnapManager.exe",
            "ScanBack.exe",
            "EPM.exe",
            "DellDocHub.exe",
        ]

        # Check registry entries for installed utilities
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
            ) as key:
                for i in range(0, winreg.QueryInfoKey(key)[0]):
                    try:
                        subkey = winreg.EnumKey(key, i)
                        with winreg.OpenKey(key, subkey) as app_key:
                            try:
                                install_location = winreg.QueryValueEx(
                                    app_key, "InstallLocation"
                                )[0]
                                for exe in utility_executables:
                                    possible_path = os.path.join(install_location, exe)
                                    if os.path.exists(possible_path):
                                        self.scanner = possible_path
                                        print(
                                            f"Scanner Utility detected via Registry: {possible_path}"
                                        )
                                        return True
                            except FileNotFoundError:
                                continue
                    except EnvironmentError:
                        continue
        except Exception as e:
            print(f"Registry search failed: {e}")

        # Scan common installation folders
        common_paths = [r"C:\Program Files", r"C:\Program Files (x86)"]
        for path in common_paths:
            for root, _, files in os.walk(path):
                for exe in utility_executables:
                    if exe in files:
                        self.scanner = os.path.join(root, exe)
                        print(
                            f"Scanner Utility detected via Folder Search: {self.scanner}"
                        )
                        return True
        return False

    ### ---------------------------
    ### Start Scanning
    ### ---------------------------
    def start_scan(self, save_path=None):
        """Attempt scanning based on detected method."""
        if self.scanner_type == "WIA":
            self.scan_wia(save_path)
        elif self.scanner_type == "TWAIN":
            self.scan_twain(save_path)
        elif self.scanner_type == "UTILITY":
            self.scan_utility(save_path)
        else:
            print("No scanner method available.")

    ### ---------------------------
    ### WIA Scanning
    ### ---------------------------
    def scan_wia(self, save_path):
        try:
            print("Scanning document via WIA...")
            img = self.scanner.Items(1).Transfer()

            save_path = save_path or os.path.join(
                os.path.expanduser("~"), "Documents", "scanned_image.jpg"
            )
            img.SaveFile(save_path)
            print(f"Scanning successful! Image saved at: {save_path}")

        except Exception as e:
            print(f"WIA Scanning failed: {e}")

    ### ---------------------------
    ### Utility-based Scanning Process
    ### ---------------------------
    def scan_utility(self, save_path):
        try:
            print(f"Triggering scanner utility: {self.scanner}")
            subprocess.run([self.scanner], check=True)
            print(
                "Scanner Utility successfully triggered. Check the default save location for your scanned image."
            )
        except Exception as e:
            print(f"Scanner Utility failed: {e}")


if __name__ == "__main__":
    scanner = ScannerManager()

    if scanner.detect_scanner():
        save_path = os.path.join(
            os.path.expanduser("~"), "Documents", "scanned_image.jpg"
        )
        scanner.start_scan(save_path)
    else:
        print("No scanner detected. Please ensure your scanner is connected.")
