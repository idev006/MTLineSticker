# Install.bat workflow design (2026-11-30, revision 3)

Status: **implemented 2026-11-30** in `engine/tools/studio_launcher.ps1` (evidence: QA report entry "Install.bat workflow").   Owner request: make the `Install.bat` workflow complete and easy. The owner runs the program from source with `Install.bat` / `Start.bat`; no installer ZIP or EXE is wanted.

Revision 2 made the design smaller. It keeps what protects the owner's real use (one PC, the code updated from time to time, sometimes a new PC) and drops extras.

Revision 3 follows the owner's decisions:
- The installer does **not** install Python. It does not use winget, and it does not run `py install`.
- The PC must already have the **`py` command** with a 64-bit Python 3.12+ (implementation finding: the pinned numpy 2.5.3 has no Python 3.11 wheels; 3.12 and 3.13 were checked with `pip install --dry-run`). Either Python Install Manager or the classic Python launcher (`py.exe` from the python.org installer) is accepted.

## 1. Current behaviour

`Install.bat` runs `engine/tools/studio_launcher.ps1 -Action Setup`, which:

1. Requires Python Install Manager (`py list --format=json`); if missing, stops with an English message.
2. If there is no `.venv`, checks 64-bit Python 3.11+ via `py -3` and creates `.venv`. If `.venv` exists but is broken, stops.
3. Runs `pip install -e ./engine[desktop]`, then `pip check`, then the Desktop `--smoke-test`.

## 2. Gaps, by real risk

| Priority | Gap | Why it matters |
|---|---|---|
| **P1** | Package versions are not pinned (`>=` only) | A new PySide6/numpy/OpenCV release can break a fresh install while the owner's PC keeps working. This is the most likely failure. |
| **P1** | After updating the code, `Start.bat` does not notice that packages changed | New code that needs a new or newer package fails at start with an ImportError, and the user doesn't know to rerun Install.bat. |
| **P1** | A broken `.venv` stops setup ("repair it") | This happens after copying the folder to another PC or removing/upgrading Python. |
| **P1** | English messages, no steps, no log | When it fails, the owner cannot tell where, and the output is gone once the window closes. |
| P2 | `py` missing, or the only Python is unsuitable (32-bit or older than 3.11) | Prerequisite, not installed by the script: a clear Thai message lists what to install and how to check it (`py -0`). |
| P2 | Network, disk-full, or 32-bit errors appear as raw pip output | Clear Thai causes are needed. |
| P3 | Project inside Google Drive/OneDrive | A warning only; the current project is on a local drive. |
| dropped | Desktop shortcut, `-Yes` option, separate disk-space step | They add questions without reducing risk. |

## 3. References

- Python on Windows provides the `py` command through Python Install Manager or the classic Python launcher. `py -0` lists the installed runtimes, and `py -3.14` selects one. These are given only as instructions; the script installs nothing. <https://www.python.org/downloads/latest/pymanager/>, <https://docs.python.org/3/using/windows.html>, <https://learn.microsoft.com/windows/python>
- Constraints files (`pip install -c`) pin tested versions without changing package metadata (pip user guide).

## 4. Workflow (5 steps)

```
Install.bat
 [1/5] ตรวจเครื่อง     64-bit Windows; folder writable; warn if under Google Drive/OneDrive
 [2/5] Python          requires the `py` command; picks 64-bit 3.14 if present, else the newest 64-bit 3.12+
                       `py` missing → stop: "ต้องมีคำสั่ง py ก่อน" + how to install Python from python.org and check with `py -0`
                       no suitable runtime → stop: list what `py -0` found and what is needed (64-bit, 3.12+)
                       (nothing is installed by the script)
 [3/5] .venv           missing → create · working → reuse · broken → rename to .venv-broken-YYYYMMDD-HHMMSS, create new
 [4/5] ติดตั้งแพ็กเกจ   pip install -e ./engine[desktop] -c engine/constraints-windows.txt
                       then write .venv/mt-install.json (Python version + hash of pyproject and constraints)
 [5/5] ตรวจ            pip check + Desktop --smoke-test
 เสร็จ: "ติดตั้งเสร็จ เปิดโปรแกรมด้วย Start.bat" (from Start.bat: "ติดตั้งเสร็จ กำลังเปิดโปรแกรมต่อ", then it opens)
```

- Every run writes `logs/install-YYYYMMDD-HHMMSS.log`. `logs/` goes in `.gitignore`, and only the last 10 logs are kept.
- A failure message says, in Thai: the step, the probable cause (no internet / disk full / Python missing), what to do, and the log path.
- **`Start.bat` check:** compare `.venv/mt-install.json` with the current `pyproject.toml` and constraints.
  - If `.venv` is missing or broken, or the hashes differ, say "ต้องติดตั้ง/อัปเดตแพ็กเกจก่อน" and run Install.bat after one Enter (or Y/N).
  - Otherwise start as today; the check costs well under a second.
- **`Install.bat -Upgrade`** is for testing updates only. It ignores constraints and installs the newest packages. If the tests and e2e pass, regenerate `engine/constraints-windows.txt` with `pip freeze`, as described in the developer notes.

### Pinned versions (tested on the owner's PC)

| Package | Version |
|---|---|
| Python | 3.14.1 (3.14 preferred; 3.12+ accepted) |
| PySide6 / PySide6_Essentials / PySide6_Addons / shiboken6 | 6.11.2 |
| numpy | 2.5.3 |
| opencv-python | 5.0.0.93 |
| Pillow | 12.3.0 |

Developers are not locked: `pyproject.toml` keeps its `>=` ranges.

## 5. What stays the same

- The root `.venv`, an editable install, the smoke test, no administrator rights, no EXE/ZIP.
- Nothing is downloaded except Python packages through pip. Python itself is never installed by the script.
- `.venv`, user images, projects and QSettings are never deleted or reset.

## 6. Tests and evidence plan

- **pytest calling the launcher with stubbed commands:**
  - `py` missing → stops with instructions
  - only 32-bit or old runtimes → stops
  - the classic launcher is accepted
  - broken `.venv` → renamed, not deleted
  - constraints passed to pip
  - install marker written
  - Start detects changed hashes
  - Thai failure messages include the log path
  - sync-folder warning
- **Real runs on this PC:**
  - fresh copy into `output/install-check/` (timed)
  - re-run (reuse path)
  - edited `pyproject.toml` → Start asks to update
  - deliberately broken `.venv` → repaired
- **Owner check:** a PC without `py` should show the Thai prerequisite message. Windows Sandbox can be used for this if it is available; it cannot be verified here.

## 7. Out of scope

Installer EXE/MSI/ZIP, `git pull` auto-update, offline install (a wheel cache can be added later), desktop shortcut.
