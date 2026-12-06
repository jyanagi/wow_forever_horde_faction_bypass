"""
World of Warcraft Enter Automation
Randomized Interval / Dual Enter Edition

Requirements:
    Windows 10/11
    Python 3.10 or newer

Dependencies:
    Python standard library only

Controls:
    F6 - Start / Pause
    F7 - Exit

Administrator privileges are not normally required.
"""

import argparse
import ctypes
import ctypes.wintypes as wt
import os
import sys
import time
import threading
import random


# ==========================================================
# Default configuration
# ==========================================================

DEFAULT_MIN_DELAY_SECONDS = 30
DEFAULT_MAX_DELAY_SECONDS = 120
DEFAULT_ENTER_PAIR_DELAY_SECONDS = 1.0
DEFAULT_MAX_ATTEMPTS = 1000
DEFAULT_TIMEOUT_SECONDS = 600

WOW_WINDOW_TITLE = "World of Warcraft"

WOW_EXECUTABLES = {
    "wow.exe",
    "wowclassic.exe",
    "wowclassict.exe",
    "wow-64.exe",
}


# ==========================================================
# Windows platform validation
# ==========================================================

if sys.platform != "win32":
    sys.exit("This script requires Microsoft Windows.")


# ==========================================================
# Windows constants
# ==========================================================

WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_HOTKEY = 0x0312

VK_RETURN = 0x0D
VK_F6 = 0x75
VK_F7 = 0x76

MOD_NOREPEAT = 0x4000
PM_REMOVE = 0x0001

HOTKEY_TOGGLE = 1
HOTKEY_EXIT = 2

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


# ==========================================================
# Windows API definitions
# ==========================================================

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

WNDENUMPROC = ctypes.WINFUNCTYPE(
    wt.BOOL,
    wt.HWND,
    wt.LPARAM
)

user32.EnumWindows.argtypes = [
    WNDENUMPROC,
    wt.LPARAM
]
user32.EnumWindows.restype = wt.BOOL

user32.IsWindow.argtypes = [wt.HWND]
user32.IsWindow.restype = wt.BOOL

user32.IsWindowVisible.argtypes = [wt.HWND]
user32.IsWindowVisible.restype = wt.BOOL

user32.GetWindowTextLengthW.argtypes = [wt.HWND]
user32.GetWindowTextLengthW.restype = ctypes.c_int

user32.GetWindowTextW.argtypes = [
    wt.HWND,
    wt.LPWSTR,
    ctypes.c_int
]
user32.GetWindowTextW.restype = ctypes.c_int

user32.GetWindowThreadProcessId.argtypes = [
    wt.HWND,
    ctypes.POINTER(wt.DWORD)
]
user32.GetWindowThreadProcessId.restype = wt.DWORD

user32.PostMessageW.argtypes = [
    wt.HWND,
    wt.UINT,
    wt.WPARAM,
    wt.LPARAM
]
user32.PostMessageW.restype = wt.BOOL

user32.RegisterHotKey.argtypes = [
    wt.HWND,
    ctypes.c_int,
    wt.UINT,
    wt.UINT
]
user32.RegisterHotKey.restype = wt.BOOL

user32.UnregisterHotKey.argtypes = [
    wt.HWND,
    ctypes.c_int
]
user32.UnregisterHotKey.restype = wt.BOOL

user32.PeekMessageW.argtypes = [
    ctypes.POINTER(wt.MSG),
    wt.HWND,
    wt.UINT,
    wt.UINT,
    wt.UINT
]
user32.PeekMessageW.restype = wt.BOOL

kernel32.OpenProcess.argtypes = [
    wt.DWORD,
    wt.BOOL,
    wt.DWORD
]
kernel32.OpenProcess.restype = wt.HANDLE

kernel32.CloseHandle.argtypes = [wt.HANDLE]
kernel32.CloseHandle.restype = wt.BOOL

kernel32.QueryFullProcessImageNameW.argtypes = [
    wt.HANDLE,
    wt.DWORD,
    wt.LPWSTR,
    ctypes.POINTER(wt.DWORD)
]
kernel32.QueryFullProcessImageNameW.restype = wt.BOOL


# ==========================================================
# Utility functions
# ==========================================================

def status(message):
    timestamp = time.strftime("%H:%M:%S")
    print(f"[{timestamp}] {message}", flush=True)


def get_process_id(hwnd):
    pid = wt.DWORD()

    user32.GetWindowThreadProcessId(
        hwnd,
        ctypes.byref(pid)
    )

    return pid.value


def get_process_name(pid):

    handle = kernel32.OpenProcess(
        PROCESS_QUERY_LIMITED_INFORMATION,
        False,
        pid
    )

    if not handle:
        return None

    try:
        size = wt.DWORD(32768)
        buffer = ctypes.create_unicode_buffer(size.value)

        success = kernel32.QueryFullProcessImageNameW(
            handle,
            0,
            buffer,
            ctypes.byref(size)
        )

        if not success:
            return None

        return os.path.basename(buffer.value).lower()

    finally:
        kernel32.CloseHandle(handle)


def get_window_title(hwnd):

    length = user32.GetWindowTextLengthW(hwnd)

    if length <= 0:
        return ""

    buffer = ctypes.create_unicode_buffer(length + 1)

    user32.GetWindowTextW(
        hwnd,
        buffer,
        length + 1
    )

    return buffer.value


def find_wow_window():

    matches = []

    @WNDENUMPROC
    def callback(hwnd, lparam):

        if not user32.IsWindowVisible(hwnd):
            return True

        title = get_window_title(hwnd)

        if title.casefold() != WOW_WINDOW_TITLE.casefold():
            return True

        pid = get_process_id(hwnd)
        executable = get_process_name(pid)

        if executable in WOW_EXECUTABLES:
            matches.append((hwnd, pid, executable))

        return True

    user32.EnumWindows(callback, 0)

    return matches


# ==========================================================
# Automation controller
# ==========================================================

class WoWEnterSpammer:

    def __init__(
        self,
        min_delay,
        max_delay,
        pair_delay,
        max_attempts,
        timeout
    ):

        self.min_delay = min_delay
        self.max_delay = max_delay
        self.pair_delay = pair_delay
        self.max_attempts = max_attempts
        self.timeout = timeout

        self.running = threading.Event()
        self.shutdown = threading.Event()
        self.lock = threading.Lock()

        self.hwnd = None
        self.pid = None

        self.total_cycles = 0
        self.session_cycles = 0
        self.total_keypresses = 0

        self.started_at = None
        self.next_attempt = None

        # Tracks whether the first or second Enter is due.
        self.press_number = 1

        self.worker = None

    # ------------------------------------------------------
    # Validate target window
    # ------------------------------------------------------

    def validate_window(self):

        if not self.hwnd:
            return False

        if not user32.IsWindow(self.hwnd):
            return False

        if get_process_id(self.hwnd) != self.pid:
            return False

        title = get_window_title(self.hwnd)

        return (
            title.casefold()
            == WOW_WINDOW_TITLE.casefold()
        )

    # ------------------------------------------------------
    # Send a single Enter press
    # ------------------------------------------------------

    def send_enter(self):

        if not self.validate_window():
            return False

        keydown = ctypes.c_int32(0x001C0001).value
        keyup = ctypes.c_int32(0xC01C0001).value

        ctypes.set_last_error(0)

        if not user32.PostMessageW(
            self.hwnd,
            WM_KEYDOWN,
            VK_RETURN,
            keydown
        ):
            status(
                f"Key-down failed. "
                f"Windows error: {ctypes.get_last_error()}"
            )
            return False

        time.sleep(0.02)

        if not user32.PostMessageW(
            self.hwnd,
            WM_KEYUP,
            VK_RETURN,
            keyup
        ):
            status(
                f"Key-up failed. "
                f"Windows error: {ctypes.get_last_error()}"
            )
            return False

        self.total_keypresses += 1

        return True

    # ------------------------------------------------------
    # Pause automation
    # ------------------------------------------------------

    def pause(self, reason="Paused"):

        self.running.clear()
        self.next_attempt = None
        self.press_number = 1

        status(
            f"{reason} | "
            f"Session cycles: {self.session_cycles} | "
            f"Total cycles: {self.total_cycles} | "
            f"Total Enter presses: {self.total_keypresses}"
        )

    # ------------------------------------------------------
    # Start / Pause hotkey
    # ------------------------------------------------------

    def toggle(self):

        with self.lock:

            if self.running.is_set():
                self.pause()
                return

            matches = find_wow_window()

            if not matches:
                status("World of Warcraft window not found.")
                return

            if len(matches) > 1:
                status(
                    "Multiple WoW windows detected. "
                    "Close additional clients before starting."
                )
                return

            self.hwnd, self.pid, executable = matches[0]

            self.session_cycles = 0
            self.press_number = 1

            self.started_at = time.monotonic()
            self.next_attempt = self.started_at

            status(f"Target executable: {executable}")
            status(f"Process ID: {self.pid}")
            status(f"Window handle: {self.hwnd}")

            status(
                f"Automation started | "
                f"Random interval: "
                f"{self.min_delay}-{self.max_delay} seconds"
            )

            self.running.set()

    # ------------------------------------------------------
    # Main automation loop
    # ------------------------------------------------------

    def spam_loop(self):

        while not self.shutdown.is_set():

            if not self.running.wait(timeout=0.1):
                continue

            with self.lock:

                if self.shutdown.is_set():
                    break

                if not self.running.is_set():
                    continue

                if not self.validate_window():
                    self.pause("Target window no longer valid")
                    continue

                now = time.monotonic()
                elapsed = now - self.started_at

                if elapsed >= self.timeout:
                    self.pause("Session timeout reached")
                    continue

                if self.session_cycles >= self.max_attempts:
                    self.pause("Maximum cycles reached")
                    continue

                if now >= self.next_attempt:

                    # ======================================
                    # First Enter
                    # ======================================

                    if self.press_number == 1:

                        if not self.send_enter():
                            self.pause(
                                "Unable to send first Enter"
                            )
                            continue

                        status(
                            f"Cycle #{self.session_cycles + 1} | "
                            f"Enter 1/2 sent"
                        )

                        self.press_number = 2

                        self.next_attempt = (
                            time.monotonic()
                            + self.pair_delay
                        )

                    # ======================================
                    # Second Enter
                    # ======================================

                    else:

                        if not self.send_enter():
                            self.pause(
                                "Unable to send second Enter"
                            )
                            continue

                        status(
                            f"Cycle #{self.session_cycles + 1} | "
                            f"Enter 2/2 sent"
                        )

                        self.session_cycles += 1
                        self.total_cycles += 1
                        self.press_number = 1

                        if self.session_cycles >= self.max_attempts:
                            self.pause("Maximum cycles reached")
                            continue

                        # Select the next randomized interval.

                        random_delay = random.uniform(
                            self.min_delay,
                            self.max_delay
                        )

                        self.next_attempt = (
                            time.monotonic() + random_delay
                        )

                        next_time = time.strftime(
                            "%H:%M:%S",
                            time.localtime(
                                time.time() + random_delay
                            )
                        )

                        status(
                            f"Cycle complete | "
                            f"Total cycles: {self.total_cycles} | "
                            f"Enter presses: {self.total_keypresses}"
                        )

                        status(
                            f"Next cycle in "
                            f"{random_delay:.2f} seconds "
                            f"({next_time})"
                        )

            # Remain responsive to pause and exit commands.

            self.shutdown.wait(0.1)

    # ------------------------------------------------------
    # Exit automation
    # ------------------------------------------------------

    def stop(self):

        self.running.clear()
        self.shutdown.set()

        status(
            f"Exiting | "
            f"Total cycles: {self.total_cycles} | "
            f"Total Enter presses: {self.total_keypresses}"
        )

    # ------------------------------------------------------
    # Startup banner
    # ------------------------------------------------------

    def print_banner(self):

        average_delay = (
            self.min_delay + self.max_delay
        ) / 2

        average_cycle_duration = (
            average_delay
            + self.pair_delay
            + 0.04
        )

        average_rate = 3600 / average_cycle_duration

        print()
        print("=" * 65)
        print("       World of Warcraft Enter Automation")
        print("       Randomized Interval / Dual Enter")
        print("=" * 65)
        print(f"  Minimum interval:  {self.min_delay} seconds")
        print(f"  Maximum interval:  {self.max_delay} seconds")
        print(f"  Average interval:  {average_delay:.1f} seconds")
        print(f"  Enter pair delay:  {self.pair_delay} seconds")
        print("  Enter presses:     2 per cycle")
        print(f"  Estimated rate:    {average_rate:.1f} cycles/hour")
        print(f"  Maximum cycles:    {self.max_attempts}")
        print(f"  Session timeout:   {self.timeout} seconds")
        print("  F6:                Start / Pause")
        print("  F7:                Exit")
        print("  Dependencies:      None")
        print("  Administrator:     Not required normally")
        print("=" * 65)
        print()

    # ------------------------------------------------------
    # Register hotkeys and start worker
    # ------------------------------------------------------

    def start(self):

        self.print_banner()

        registered = []

        try:

            hotkeys = [
                (HOTKEY_TOGGLE, VK_F6),
                (HOTKEY_EXIT, VK_F7)
            ]

            for hotkey_id, virtual_key in hotkeys:

                success = user32.RegisterHotKey(
                    None,
                    hotkey_id,
                    MOD_NOREPEAT,
                    virtual_key
                )

                if not success:
                    raise ctypes.WinError(
                        ctypes.get_last_error()
                    )

                registered.append(hotkey_id)

            self.worker = threading.Thread(
                target=self.spam_loop,
                daemon=True
            )

            self.worker.start()

            status("Ready. Press F6 to start.")

            message = wt.MSG()

            while not self.shutdown.is_set():

                while user32.PeekMessageW(
                    ctypes.byref(message),
                    None,
                    0,
                    0,
                    PM_REMOVE
                ):

                    if message.message == WM_HOTKEY:

                        if message.wParam == HOTKEY_TOGGLE:
                            self.toggle()

                        elif message.wParam == HOTKEY_EXIT:
                            self.stop()
                            break

                self.shutdown.wait(0.025)

        except KeyboardInterrupt:
            self.stop()

        except OSError as error:
            status(f"Windows API error: {error}")
            status("F6 or F7 may already be registered.")

        finally:

            self.running.clear()
            self.shutdown.set()

            if self.worker:
                self.worker.join(timeout=2)

            for hotkey_id in registered:
                user32.UnregisterHotKey(
                    None,
                    hotkey_id
                )

            status("Cleanup complete.")


# ==========================================================
# Command-line arguments
# ==========================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "World of Warcraft Enter Automation "
            "with randomized intervals and dual Enter presses"
        )
    )

    parser.add_argument(
        "--min-delay",
        type=float,
        default=DEFAULT_MIN_DELAY_SECONDS,
        help="Minimum randomized interval in seconds"
    )

    parser.add_argument(
        "--max-delay",
        type=float,
        default=DEFAULT_MAX_DELAY_SECONDS,
        help="Maximum randomized interval in seconds"
    )

    parser.add_argument(
        "--pair-delay",
        type=float,
        default=DEFAULT_ENTER_PAIR_DELAY_SECONDS,
        help="Delay between the two Enter presses in seconds"
    )

    parser.add_argument(
        "-m",
        "--max-attempts",
        type=int,
        default=DEFAULT_MAX_ATTEMPTS,
        help="Maximum completed cycles per session"
    )

    parser.add_argument(
        "-t",
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
        help="Maximum session duration in seconds"
    )

    args = parser.parse_args()

    if not 1 <= args.min_delay <= 86400:
        parser.error(
            "Minimum delay must be between "
            "1 and 86400 seconds."
        )

    if not args.min_delay <= args.max_delay <= 86400:
        parser.error(
            "Maximum delay must be greater than or equal "
            "to minimum delay and no greater than 86400."
        )

    if not 0.1 <= args.pair_delay <= 60:
        parser.error(
            "Pair delay must be between "
            "0.1 and 60 seconds."
        )

    if args.max_attempts < 1:
        parser.error("Maximum attempts must be positive.")

    if args.timeout < 1:
        parser.error("Timeout must be positive.")

    spammer = WoWEnterSpammer(
        min_delay=args.min_delay,
        max_delay=args.max_delay,
        pair_delay=args.pair_delay,
        max_attempts=args.max_attempts,
        timeout=args.timeout
    )

    spammer.start()


if __name__ == "__main__":
    main()