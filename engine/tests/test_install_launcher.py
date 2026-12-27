"""Install.bat / Start.bat launcher (docs/architecture/INSTALL_WORKFLOW_DESIGN.md, revision 3).

Runs engine/tools/studio_launcher.ps1 with Windows PowerShell in a throw-away
project copy. A fake `py` is put on PATH; the script never installs Python.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(os.name != 'nt' or not shutil.which('powershell.exe'),
                                reason='Windows PowerShell launcher')

ROOT = Path(__file__).resolve().parents[2]
LAUNCHER = ROOT / 'engine' / 'tools' / 'studio_launcher.ps1'
BASE_PYTHON = Path(getattr(sys, '_base_executable', sys.executable))
SYSTEM = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32')


def project(tmp_path, name='app'):
    root = tmp_path / name
    (root / 'engine' / 'tools').mkdir(parents=True)
    shutil.copy2(LAUNCHER, root / 'engine' / 'tools' / LAUNCHER.name)
    (root / 'engine' / 'pyproject.toml').write_text(
        '[project]\nname = "mt-test-dummy"\nversion = "0"\ndependencies = ["mt-package-that-does-not-exist==1"]\n'
        '[project.optional-dependencies]\ndesktop = []\n', encoding='utf-8')
    (root / 'engine' / 'constraints-windows.txt').write_text('numpy==2.5.3\n', encoding='utf-8')
    return root


def fake_py(tmp_path, listing):
    bin_dir = tmp_path / 'bin'; bin_dir.mkdir(parents=True, exist_ok=True)
    (bin_dir / 'listing.txt').write_text(listing, encoding='utf-8')
    (bin_dir / 'py.cmd').write_text('@echo off\r\ntype "%~dp0listing.txt"\r\nexit /b 0\r\n', encoding='utf-8')
    return bin_dir


def env_with(path_dirs, **extra):
    env = {k: v for k, v in os.environ.items() if k.upper() not in ('PATH', 'PYTHONHOME', 'PYTHONPATH', 'VIRTUAL_ENV')}
    env['PATH'] = os.pathsep.join([*map(str, path_dirs), SYSTEM, os.path.join(SYSTEM, 'WindowsPowerShell', 'v1.0')])
    env.update(extra)
    return env


def run(root, action, env, timeout=180):
    script = root / 'engine' / 'tools' / LAUNCHER.name
    result = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script),
                             '-Action', action, '-NoPause'], capture_output=True, env=env, timeout=timeout)
    return result.returncode, result.stdout.decode('utf-8', 'replace') + result.stderr.decode('utf-8', 'replace')


def dot_source(root, body, env):
    script = root / 'engine' / 'tools' / LAUNCHER.name
    command = f"[Console]::OutputEncoding=[Text.Encoding]::UTF8; . '{script}'; {body}"
    result = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', command],
                            capture_output=True, env=env, timeout=120)
    assert result.returncode == 0, result.stderr.decode('utf-8', 'replace')
    return result.stdout.decode('utf-8', 'replace').strip()


def test_launcher_is_utf8_with_bom():
    assert LAUNCHER.read_bytes().startswith(b'\xef\xbb\xbf')     # Windows PowerShell 5.1 needs it for Thai


def test_missing_py_stops_with_thai_instructions_and_a_log(tmp_path):
    root = project(tmp_path / 'My Drive')                          # also a sync folder
    code, out = run(root, 'Setup', env_with([]))
    assert code == 3
    assert 'ไม่พบคำสั่ง py' in out and 'py -0' in out and 'ซิงก์' in out
    logs = list((root / 'logs').glob('install-*.log'))
    assert len(logs) == 1 and str(logs[0].name) in out
    assert not (root / '.venv').exists()


def test_runtimes_are_read_from_both_launcher_formats(tmp_path):
    root = project(tmp_path)
    escaped = str(BASE_PYTHON).replace('\\', '\\\\')
    formats = {
        'manager': json.dumps({'versions': [{'tag': '3.14', 'executable': str(BASE_PYTHON)}]}),
        'classic': f' -V:3.14 *        {BASE_PYTHON}\n -V:2.7           C:\\Nope\\python.exe\n',
        'escaped': f'{{"executable": "{escaped}"}}',
    }
    for name, listing in formats.items():
        bin_dir = fake_py(tmp_path / name, listing)
        out = dot_source(root, f"$r = Get-PyRuntimes '{bin_dir / 'py.cmd'}'; $s = Select-Runtime $r.Runtimes; "
                               "'MINOR=' + $s.Minor + ' BITS=' + $s.Bits", env_with([bin_dir]))
        assert f'MINOR={sys.version_info.minor} BITS=64' in out, (name, out)


def test_no_suitable_runtime_lists_what_was_found(tmp_path):
    root = project(tmp_path)
    bin_dir = fake_py(tmp_path, ' -V:3.10          C:\\Missing\\python.exe\n')
    code, out = run(root, 'Setup', env_with([bin_dir]))
    assert code == 3 and 'ไม่พบ Python ที่ใช้ได้' in out and '(ไม่พบ)' in out
    assert 'py install 3.14' in out                                # Install Manager without a runtime
    assert not (root / '.venv').exists()


def test_desktop_opens_detached_and_reports_an_early_crash(tmp_path):
    root = project(tmp_path)
    python = str(BASE_PYTHON).replace("'", "''")
    out = dot_source(root, f"$p = Start-DesktopWindow '{python}' @('-c', 'import time; time.sleep(30)') 1500; "
                           "'RUNNING=' + (-not $p.HasExited); Stop-Process -Id $p.Id", env_with([]))
    assert 'RUNNING=True' in out                                   # still open: the console may close
    script = root / 'engine' / 'tools' / LAUNCHER.name
    command = (f"[Console]::OutputEncoding=[Text.Encoding]::UTF8; . '{script}'; "
               f"try {{ Start-DesktopWindow '{python}' @('-c', 'import sys; sys.stderr.write(\"boom here\"); sys.exit(3)') 5000 }} "
               "catch { $_.Exception.Message }")
    result = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', command],
                            capture_output=True, env=env_with([]), timeout=120)
    text = result.stdout.decode('utf-8', 'replace')
    assert 'โปรแกรมเปิดไม่ขึ้น (รหัส 3)' in text and 'boom here' in text and 'desktop-' in text
    assert len(list((root / 'logs').glob('desktop-*.log'))) == 2


@pytest.mark.skipif(sys.version_info < (3, 12), reason='installer requires Python 3.12+')
def test_broken_venv_is_kept_and_rebuilt_and_start_detects_changes(tmp_path):
    root = project(tmp_path)
    (root / '.venv' / 'Scripts').mkdir(parents=True)               # no python.exe: broken
    (root / '.venv' / 'keep.txt').write_text('user data', encoding='utf-8')
    bin_dir = fake_py(tmp_path, f' -V:3.{sys.version_info.minor} *  {BASE_PYTHON}\n')
    code, out = run(root, 'Setup', env_with([bin_dir], PIP_NO_INDEX='1'), timeout=300)
    backups = list(root.glob('.venv-broken-*'))
    assert len(backups) == 1 and (backups[0] / 'keep.txt').read_text(encoding='utf-8') == 'user data'
    assert (root / '.venv' / 'Scripts' / 'python.exe').is_file()   # rebuilt from the py runtime
    assert code == 3 and 'ติดตั้งแพ็กเกจไม่สำเร็จ' in out and 'บันทึกการติดตั้ง' in out
    assert not (root / '.venv' / 'mt-install.json').exists()       # marker only after a full pass
    env = env_with([bin_dir])
    state = lambda: dot_source(root, "Test-InstallCurrent", env)
    assert 'ยังไม่มีบันทึกการติดตั้ง' in state()
    dot_source(root, "$f = Get-InstallFingerprint; @{pyproject=$f.pyproject; constraints=$f.constraints} | "
                     "ConvertTo-Json | Set-Content -LiteralPath $Marker -Encoding UTF8", env)
    assert state() == 'ok'
    pyproject = root / 'engine' / 'pyproject.toml'
    pyproject.write_text(pyproject.read_text(encoding='utf-8') + '# changed\n', encoding='utf-8')
    assert 'อัปเดต' in state()
    code, out = run(root, 'Desktop', env)                          # Start.bat asks for Install.bat
    assert code == 3 and 'Install.bat' in out


def test_setup_from_start_says_the_program_opens_next():
    text = LAUNCHER.read_text(encoding='utf-8-sig')
    desktop = text[text.index("'Desktop' {"):text.index("'Test' {")]
    assert 'Invoke-Setup -FromStart' in desktop                    # Start.bat opens it right after
    assert 'ติดตั้งเสร็จ กำลังเปิดโปรแกรมต่อ' in text and 'ติดตั้งเสร็จ เปิดโปรแกรมด้วย Start.bat' in text


def test_pip_failure_causes_are_explained(tmp_path):
    root = project(tmp_path)
    out = dot_source(root, "Get-PipCause 'OSError: [Errno 28] No space left on device'; "
                           "Get-PipCause 'NewConnectionError: Failed to establish a new connection'", env_with([]))
    assert 'ดิสก์เต็ม' in out and 'อินเทอร์เน็ต' in out


def test_program_starts_with_the_code_next_to_the_launcher():
    """A copied folder must not run the folder its .venv was installed from."""
    text = (Path(__file__).resolve().parents[1] / 'tools' / 'studio_launcher.ps1').read_text(encoding='utf-8-sig')
    assert "$env:PYTHONPATH = Join-Path $ProjectRoot 'engine/src'" in text
    desktop = text[text.index("'Desktop' {"):text.index("'Test' {")]
    assert desktop.index('Invoke-Setup') < desktop.index('Use-OwnCode') < desktop.index('Start-DesktopWindow')


def test_untested_python_is_not_chosen_and_build_tools_are_pinned(tmp_path):
    root = project(tmp_path)
    text = LAUNCHER.read_text(encoding='utf-8-sig')
    out = dot_source(root, "$r = @([pscustomobject]@{Path='a';Major=3;Minor=15;Micro=0;Bits=64;Text='3.15'}, "
                           "[pscustomobject]@{Path='b';Major=3;Minor=13;Micro=2;Bits=64;Text='3.13'}); "
                           "(Select-Runtime $r).Path", env_with([]))
    assert out.strip().splitlines()[-1] == 'b'
    assert "Remove-Item -LiteralPath $Marker" in text and '--build-constraint' in text
    pins = (ROOT / 'engine' / 'build-constraints-windows.txt').read_text(encoding='utf-8')
    assert 'setuptools==' in pins


def test_batch_files_pause_only_when_the_script_could_not_run(tmp_path):
    for name in ('Start.bat', 'Install.bat'):
        text = (ROOT / name).read_text(encoding='ascii')
        assert 'if not "%code%"=="0" if not "%code%"=="3"' in text and 'exit /b %code%' in text
