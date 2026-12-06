# World of Warcraft Horde Faction Bypass

A lightweight, dependency-free Python utility for sending automated Enter key presses to a World of Warcraft window using native Windows APIs. Supports background message posting, randomized intervals, paired Enter presses, global hotkeys, and session limits.

## Attribution

This project is a modified version of [wow-faction-bypass-bot](https://github.com/resl1337/wow-faction-bypass-bot), originally created by [resl1337](https://github.com/resl1337). Credit for the original implementation and its background keyboard message approach belongs to the original author.

This derivative retains the Win32 `PostMessageW` approach and F6/F7 controls while revising dependency handling, scheduling, validation, and session management. The original script was named `wow_enter_spammer.py`; this version is named `wow_horde_faction_bypass.py`.

## Enhancements Compared to the Original

| Feature | Original implementation | Modified implementation |
|---|---|---|
| Dependencies | Third-party `keyboard` package | Python standard library only |
| Privileges | Upstream instructions require administrator execution | Standard user execution under normal conditions |
| Global hotkeys | Keyboard hooks | Native Windows `RegisterHotKey` with cleanup |
| Input scheduling | Fixed 500 ms default delay | Randomized 30 to 120 second wait between cycles |
| Enter presses | One per iteration | Two per cycle with configurable separation |
| Target identification | Partial window title matching | Exact title and executable validation, with process ID checks |
| Multiple clients | First matching window selected | Refuses to start with multiple matching windows |
| Windows API handling | Return values not checked for message posting | Explicit API signatures and message return-value checks |
| Session limits | No automatic limits | Configurable timeout and maximum completed cycles |
| Counters | Individual attempted presses | Separate completed cycle and posted keypress counters |
| Target loss | Attempts to rediscover target | Pauses when the target becomes invalid |
| Console output | Primarily Czech | English status messages and configuration summary |

The comparison is based on the original source supplied for this revision and the upstream repository documentation. It is not a claim of improved anti-cheat compatibility or guaranteed game input processing.

## Features

- No administrative privileges required under normal conditions.
- No third-party Python packages.
- Native Windows hotkeys instead of global keyboard hooks.
- Two Enter presses per cycle with a configurable separation.
- Configurable randomized intervals between cycles.
- Target window title, executable name, and process ID validation.
- Refuses to start when multiple matching game windows are detected.
- Separate completed cycle and keypress counters.
- Configurable session timeout and maximum cycle count.
- Responsive pause and exit controls during waiting periods.
- No game file modification, process memory manipulation, or external network communication.

## Requirements

| Component | Requirement |
|---|---|
| Operating system | Windows 10 or Windows 11 |
| Python | 3.10 or newer |
| Administrative privileges | Not normally required |
| External dependencies | None |
| Virtual environment | Not required |

## Installation

### 1. Install Python

Download Python from the [official Windows download page](https://www.python.org/downloads/windows/). Select the option to add Python to PATH during installation, if available.

Verify the installation in PowerShell:

```powershell
python --version
```

### 2. Download the script

Download `wow_horde_faction_bypass.py` from this repository and save it to a local directory.

### 3. Execute the script

Open a standard, non-administrative PowerShell window, navigate to the script directory, and run:

```powershell
python .\wow_horde_faction_bypass.py
```

No additional Python packages are required.

## Usage

1. Launch World of Warcraft.
2. Navigate to the character creation screen and configure the desired character and name.
3. Execute the Python script.
4. Press F6 to start automation.
5. Press F6 again to pause automation.
6. Press F7 to terminate the application.

The game window does not need to remain in the foreground for Windows message posting to occur. The game may nevertheless reject or ignore posted messages.

## Keyboard Controls

| Key | Function |
|---|---|
| F6 | Start or pause automation |
| F7 | Terminate the application |
| Ctrl+C | Terminate from the console |

## Default Configuration

| Parameter | Default |
|---|---|
| Minimum randomized interval | 30 seconds |
| Maximum randomized interval | 120 seconds |
| Average randomized interval | 75 seconds |
| Enter presses per cycle | 2 |
| Delay between Enter presses | 1 second |
| Maximum cycles per session | 1000 |
| Session timeout | 600 seconds |
| Start/Pause hotkey | F6 |
| Exit hotkey | F7 |

## Automation Workflow

1. Validate the target World of Warcraft window.
2. Send the first Enter key press.
3. Wait for the configured pair delay.
4. Send the second Enter key press.
5. Increment the completed cycle counter.
6. Generate a randomized waiting interval.
7. Wait for the selected interval.
8. Repeat until paused, terminated, or a session limit is reached.

The first cycle begins immediately after automation starts. Both presses are unconditional. A completed cycle does not represent a confirmed character creation request.

## Command-Line Arguments

All time-based arguments are specified in seconds.

| Argument | Default | Description |
|---|---:|---|
| `--min-delay` | 30 | Minimum randomized interval |
| `--max-delay` | 120 | Maximum randomized interval |
| `--pair-delay` | 1.0 | Delay between paired Enter presses |
| `--max-attempts`, `-m` | 1000 | Maximum completed cycles per session |
| `--timeout`, `-t` | 600 | Maximum session duration |
| `--help`, `-h` | N/A | Display available arguments |

### Display available options

```powershell
python .\wow_horde_faction_bypass.py --help
```

### Specify a randomized interval

```powershell
python .\wow_horde_faction_bypass.py --min-delay 30 --max-delay 120
```

### Specify the delay between Enter presses

```powershell
python .\wow_horde_faction_bypass.py --pair-delay 2
```

### Configure session limits

```powershell
python .\wow_horde_faction_bypass.py --max-attempts 100 --timeout 3600
```

### Specify all configuration parameters

```powershell
python .\wow_horde_faction_bypass.py `
    --min-delay 30 `
    --max-delay 120 `
    --pair-delay 1 `
    --max-attempts 100 `
    --timeout 3600
```

## Permanent Configuration

Locate the default configuration section in the Python script:

```python
DEFAULT_MIN_DELAY_SECONDS = 30
DEFAULT_MAX_DELAY_SECONDS = 120
DEFAULT_ENTER_PAIR_DELAY_SECONDS = 1.0
DEFAULT_MAX_ATTEMPTS = 1000
DEFAULT_TIMEOUT_SECONDS = 600
```

Command-line arguments override these defaults.

## Supported Executables

The script validates the target process against the following executable names:

- `wow.exe`
- `wowclassic.exe`
- `wowclassict.exe`
- `wow-64.exe`

The target window title must match `World of Warcraft` (case insensitive). Additional executable names can be configured in `WOW_EXECUTABLES`.

## Python Dependencies

| Module | Purpose |
|---|---|
| `argparse` | Command-line argument processing |
| `ctypes` | Native Windows API interaction |
| `ctypes.wintypes` | Windows-specific data types |
| `os` | Executable name verification |
| `sys` | Operating system validation |
| `time` | Timing and scheduling |
| `threading` | Background execution and synchronization |
| `random` | Randomized interval generation |

All modules are included in the Python standard library. No `requirements.txt` or `pip install` commands are necessary.

## Security Considerations

The application uses native Windows APIs to identify the target application, register global hotkeys, and post keyboard messages.

The supplied source code does not implement:

- Process memory reading or modification.
- DLL injection.
- Game executable modification.
- Credential collection or keystroke recording.
- External network communication or data exfiltration.
- Registry modification.
- Windows service installation or scheduled task creation.
- Privilege escalation or system persistence.
- Antivirus or anti-cheat modification.

Windows User Interface Privilege Isolation may prevent a standard-user Python process from posting messages to an elevated application. Both Python and World of Warcraft should run under standard user privileges. Do not disable Windows security protections to enable functionality.

## Troubleshooting

### Python is not recognized

Verify that Python is installed and available through PATH:

```powershell
python --version
```

Alternatively, use the Python launcher:

```powershell
py .\wow_horde_faction_bypass.py
```

### World of Warcraft window not found

Verify that World of Warcraft is running, the window is visible, its title matches the configured title, and its executable name is supported. Both applications should run under compatible user privileges.

### Multiple World of Warcraft windows detected

The application intentionally refuses to start automation when multiple matching game windows are detected. Close additional clients before starting.

### Hotkey registration failed

Another application may already have registered F6 or F7 as a global hotkey. Close the conflicting application or modify the hotkey configuration within the script.

### Keyboard messages are not processed

Successful Windows message posting does not guarantee that World of Warcraft processes the input. Application input handling, Windows security restrictions, and game updates may affect functionality.

### Automation stops unexpectedly

Automation pauses when the session timeout or maximum cycle count is reached, the target window becomes invalid, Windows rejects a keyboard message, or the user presses F6. Review the console output to identify the reason.

## Known Limitations

- Supports Microsoft Windows only.
- Does not detect successful character creation.
- Does not inspect or interpret game dialog boxes or determine the current game interface state.
- Both Enter presses are unconditional and may interact with unintended screens.
- Completed cycles do not represent confirmed character creation requests.
- Successful Windows message posting does not guarantee successful game input.
- Randomized intervals are subject to operating system scheduling overhead.
- Compatibility with future World of Warcraft releases is not guaranteed.
- Runtime compatibility has not been independently verified.

## Disclaimer

This project is an independent utility and is not affiliated with, endorsed by, or supported by Blizzard Entertainment.

Automated interaction with World of Warcraft may violate the Blizzard End User License Agreement or other applicable game policies and may result in account suspension or closure.

Randomized intervals, background message posting, and the absence of process memory modification do not guarantee compliance with Blizzard policies or protection against account enforcement actions.

Users are responsible for reviewing applicable terms of service and understanding the potential consequences of running this software.

See the [Blizzard Legal Portal](https://www.blizzard.com/en-us/legal) for applicable policies.

## License

No explicit license was identified in the upstream repository listing. Attribution alone does not grant permission to redistribute modified source code. Confirm the original author's licensing terms or obtain permission before publishing this derivative. No new license is assigned here.
