"""UI actions."""

import logging
import time
from typing import override

import pyautogui
from PIL.Image import Image

logger = logging.getLogger(__name__)


class UIAction:
    """Perform UI actions."""

    @override
    def __init__(self) -> None:
        self.s_width, self.s_height = pyautogui.size()
        logger.info(f"Screen resolution: {self.s_width}x{self.s_height}")

        self.kr_x, self.kr_y, self.kr_w, self.kr_h = [0 for _ in range(4)]

    @staticmethod
    def full_screenshot() -> Image:
        screenshot = pyautogui.screenshot()
        logger.info("Capturing full window")
        return screenshot

    def ss_kroll_window(self) -> Image:
        x, y, w, h = int(self.kr_x), int(self.kr_y), int(self.kr_w), int(self.kr_h)
        screenshot = pyautogui.screenshot(region=(x, y, w, h))
        coors = [(x, y), (w, h)]

        logger.info(f"Capturing Kroll window screenshot @ {coors}")

        return screenshot

    @staticmethod
    def ss_portion(x, y, w, h) -> Image:
        x, y, w, h = int(x), int(y), int(w), int(h)
        screenshot = pyautogui.screenshot("portion.png", region=(x, y, w, h))
        coors = [(x, y), (x + w, y + h)]

        logger.info(f"Capturing screenshot @ {coors}")

        return screenshot

    def screenshot_to_center(
        self, x_ratio=0.5, y_ratio=0.5
    ) -> tuple[Image, tuple[int, int]]:
        x_ratio, y_ratio = x_ratio / 2, y_ratio / 2
        x, y = int(self.s_width * x_ratio), int(self.s_height * y_ratio)
        xx, yy = self.s_width - x, self.s_height - y
        w, h = xx - x, yy - y

        x, y, w, h = int(x), int(y), int(w), int(h)
        screenshot = pyautogui.screenshot(region=(x, y, w, h))

        coors = [(x, y), (x + w, y + h)]
        logger.info(f"Capturing window's center screenshot @ {coors}")

        return screenshot, (x, y)

    def write_text(self, x=None, y=None, text="", action=None) -> None:
        if x and y:
            x, y = int(x), int(y)
            self.double_click_at(x, y)
            coors = (x, y)
            logger.info(f"Writing Text: {text} @ {coors}")
            pyautogui.press("backspace")
        else:
            logger.info(f"Writing Text: {text}")

        pyautogui.write(text)
        if action:
            pyautogui.press(action)

    @staticmethod
    def double_click_at(x, y) -> None:
        x, y = int(x), int(y)
        coors = (x, y)
        logger.info(f"Double click @ {coors}")

        pyautogui.doubleClick(x, y)

    @staticmethod
    def move_cursor_at(x, y):
        x, y = int(x), int(y)
        coors = (x, y)
        logger.info(f"Move Cursor @ {coors}")

        pyautogui.moveTo(x, y, duration=1)

    @staticmethod
    def click_at(x, y) -> None:
        x, y = int(x), int(y)
        coors = (x, y)
        logger.info(f"Single click @ {coors}")

        pyautogui.click(x, y)

    @staticmethod
    def action(action=None) -> None:
        logger.info(f"Pressing button @ {action}")

        pyautogui.press(action)

    @staticmethod
    def alt_hotkey(key) -> None:
        logger.info(f"Pressing, Alt+{key}")
        pyautogui.hotkey("alt", key)

    @staticmethod
    def ctrl_hotkey(key) -> None:
        logger.info(f"Pressing, Ctrl+{key}")
        pyautogui.hotkey("ctrl", key)

    @staticmethod
    def shift_hotkey(key) -> None:
        logger.info(f"Pressing, Shift+{key}")
        pyautogui.hotkey("shift", key)

    @staticmethod
    def sleep(sec) -> None:
        logger.info(f"Waiting for {sec} sec")
        time.sleep(sec)
