# Nosewatch

Watches through your webcam whether your mouth stays open and reminds you to breathe through your nose.
Everything is analysed on your own computer; no images are stored or sent anywhere.

Windows only. Needs Python 3.12 (CPython, not PyPy) and camera access enabled for desktop apps.

## Setup

1. Download or clone this repository.
2. Install [Python 3.12](https://www.python.org/downloads/windows/).
3. Double-click `setup.bat` (needs the internet once; it installs the packages and downloads the face model).

Or by hand, in PowerShell in the project folder:

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

```powershell
.venv\Scripts\python.exe scripts\download_model.py
```

## Start

Double-click `start.bat`. On the first start a window opens: click **Calibrate** and follow the instructions.
After that the app runs as a coloured dot next to the clock. Tip: drag the icon out of the overflow menu (^) onto the
taskbar so you can always see its colour.

| Colour | Meaning |
|---|---|
| green | active |
| red | alarm |
| yellow | can't see you (no face, turned away or camera busy) |
| grey | paused |

Right-click the icon to open, pause, resume, recapture your seat or quit. Closing the window does not quit the app.

## Start with Windows

Run this once in PowerShell in the project folder:

```powershell
$d=(Get-Location).Path; if (Test-Path "$d\.venv\Scripts\pythonw.exe") { $s=(New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Startup'))\Nosewatch.lnk"); $s.TargetPath="$d\.venv\Scripts\pythonw.exe"; $s.Arguments="-m nosewatch"; $s.WorkingDirectory=$d; $s.Save(); "Autostart set up" } else { "Run this in the app folder, after setup" }
```

To remove it again:

```powershell
Remove-Item "$([Environment]::GetFolderPath('Startup'))\Nosewatch.lnk"
```

## Laptop mode

Tick **Laptop mode** under "Settings", save, then close or minimise the window. Only then does the camera take breaks.

Instead of a sound you get a red frame around the main screen. The camera runs for 12 seconds and then pauses
(20 seconds by default), unless your mouth is open right then.

- A reminder can come up to about 25 seconds later; short mouth breathing during breaks goes unnoticed.
- The statistics only count time with the camera running.
- The frame is not visible over exclusive full-screen programs; on a projector other people see it.
- The camera may capture other people. Check first whether that is allowed where you use it.

## Only my face

During calibration the app remembers where your face is and how big it is. After that only a crop around this seat is
analysed; a face elsewhere or of a different size does not count. No facial features are stored.

- If you move your laptop or chair: **Recapture seat** (window or tray menu, about 4 seconds). Your face has to be the
  nearest one to the camera while you do this.
- Somebody who sits exactly in your seat, or leans into it, is still measured.
- The camera still records other people in view; they are just not analysed.

## Limits

- A very wide open mouth (more than twice as far as during calibration) counts as yawning or eating.
- Pause the app before a video call so the camera is free. Afterwards it continues by itself.
- The camera cannot see air flow; "mouth calmly open for a while" is the substitute signal.
- A headset microphone right in front of your mouth or a very dark room disturb the detection.
- Long speaking with a permanently open mouth can cause a false alarm.
- This is not a medical measurement.

## Data

Settings, statistics and the log are stored in `%APPDATA%\Nosewatch\`.
`mediapipe` is pinned to 0.10.33 on purpose: newer versions send usage data to Google.

## Tests

```powershell
.venv\Scripts\python.exe -m pytest -q
```
