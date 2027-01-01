# ส่งโปรแกรมให้ผู้อื่นติดตั้ง

คู่มือสั้นสำหรับเจ้าของโปรแกรม ปรับปรุง 2026-12-27 · ผู้รับอ่านวิธีติดตั้งละเอียดได้ใน `docs\user\INSTALL_TH.md` (อยู่ใน ZIP แล้ว)

โปรแกรมนี้ **ไม่ใช้ PyInstaller / ไม่มี EXE** ส่งเป็น ZIP ของซอร์สโค้ด ผู้รับติดตั้ง Python เองแล้วกด Start.bat โปรแกรมจะติดตั้งแพ็กเกจให้

## 1. ใส่อะไรใน ZIP

ใส่เฉพาะสิ่งที่โปรแกรมต้องใช้ (ราว 70 ไฟล์ ZIP ราว 225 KB):

```
MTLineSticker\
  Start.bat                        เปิดโปรแกรม (ครั้งแรกติดตั้งให้)
  Install.bat                      ติดตั้งซ้ำ / ซ่อม
  README-TH.txt                    วิธีติดตั้งสั้น ๆ
  engine\pyproject.toml            รายการแพ็กเกจ
  engine\constraints-windows.txt   รุ่นแพ็กเกจที่ทดสอบแล้ว
  engine\build-constraints-windows.txt  รุ่นเครื่องมือสร้างแพ็กเกจ (setuptools)
  engine\tools\studio_launcher.ps1 ตัวติดตั้ง / เปิดโปรแกรม
  engine\src\                      โค้ดโปรแกรม (ไม่เอา __pycache__, *.egg-info)
  docs\user\                       คู่มือการใช้งาน (F1) คู่มือการติดตั้ง และตัวอย่างพรอมป์ต์ (ไม่เอาไฟล์คู่มือนี้)
```

**ห้ามใส่:**

| ไม่ส่ง | เหตุผล |
|---|---|
| `.env`, `openrouter.toml` | **มี API key ของเรา** คำสั่งในข้อ 3 ไม่คัดลอกไฟล์เหล่านี้ อย่าคลิกขวาบีบอัดทั้งโฟลเดอร์ |
| `sets\`, `data\`, `assets\`, `contracts\`, `gate-reports\` | ชุดสติกเกอร์และข้อมูลงานของเรา โปรแกรมไม่ต้องใช้ |
| `.venv`, `settings`, `output`, `results`, `logs`, `preset.json` | ใช้ข้ามเครื่องไม่ได้ / งานและไฟล์ส่วนตัว |
| `.git`, `.github`, `engine\tests`, `tools`, `scripts`, `AI_HANDOFF.md`, `docs\TECHNICAL_GUIDE.md` | ของผู้พัฒนา |

## 2. ตั้งเวลาออกรุ่น (ทุกครั้งก่อนสร้าง ZIP)

แก้บรรทัดเดียวใน `engine\src\line_sticker_pipeline\release.py` เป็นวันเวลาที่ออกรุ่นนี้:

```python
RELEASED = '2026-12-01 08:38'
```

ค่านี้แสดงที่ "ออกรุ่นเมื่อ" ในหน้า เกี่ยวกับโปรแกรม ถ้าเปลี่ยนรุ่นด้วย ให้แก้ `version` ใน `engine\pyproject.toml` (การแก้ version ทำให้ Start.bat ของผู้รับถามติดตั้งใหม่หนึ่งครั้ง ใช้เวลาไม่นาน ไม่ต้องดาวน์โหลดใหม่)

ถ้าใช้ git: commit การแก้นี้ก่อนสร้าง ZIP

## 3. สร้าง ZIP (คัดลอกคำสั่งทั้งก้อนไปวางใน PowerShell)

ได้ไฟล์ `MTLineSticker-ปีเดือนวัน.zip` บน Desktop

```powershell
$src = 'F:\programming\python\MTLineSticker'
$out = [Environment]::GetFolderPath('Desktop')
$stage = Join-Path $env:TEMP 'MTLineSticker-share\MTLineSticker'
$zip = Join-Path $out ('MTLineSticker-' + (Get-Date -Format 'yyyyMMdd') + '.zip')
Remove-Item (Split-Path $stage) -Recurse -Force -ErrorAction SilentlyContinue
robocopy $src $stage Start.bat Install.bat README-TH.txt /NJH /NJS /NFL /NDL | Out-Null
robocopy "$src\engine" "$stage\engine" pyproject.toml constraints-windows.txt build-constraints-windows.txt /NJH /NJS /NFL /NDL | Out-Null
robocopy "$src\engine\tools" "$stage\engine\tools" studio_launcher.ps1 /NJH /NJS /NFL /NDL | Out-Null
robocopy "$src\engine\src" "$stage\engine\src" /E /XD __pycache__ *.egg-info /NJH /NJS /NFL /NDL | Out-Null
robocopy "$src\docs\user" "$stage\docs\user" *.html *.md /XF SHARE_WITH_OTHERS_TH.md /NJH /NJS /NFL /NDL | Out-Null
Remove-Item $zip -ErrorAction SilentlyContinue
tar.exe -a -c -f $zip -C (Split-Path $stage) MTLineSticker
Remove-Item (Split-Path $stage) -Recurse -Force
"ZIP: $zip"
```

ใช้ `tar.exe` (มีใน Windows 10/11) แทนคลิกขวาบีบอัด เพราะได้ ZIP มาตรฐานที่แตกได้ทุกโปรแกรม

ตรวจก่อนส่ง:
- [ ] ZIP ขนาดราว 200–300 KB (ถ้าเป็น MB แปลว่ามีอะไรเกินติดไป)
- [ ] เปิดดูใน ZIP: มี `Start.bat` ไม่มี `.env` ไม่มี `openrouter.toml` ไม่มี `sets`
- [ ] เวลาใน `release.py` เป็นเวลาของรุ่นนี้

## 4. ข้อความส่งให้ผู้รับ

1. ใช้ Windows 64 บิต และต่ออินเทอร์เน็ตตอนติดตั้งครั้งแรก
2. ติดตั้ง Python 3.14 (ใช้ได้ 3.12 ถึง 3.14 รุ่นใหม่กว่านั้นยังไม่ได้ทดสอบ) จาก https://www.python.org/downloads/ ถ้าเครื่องมี Python Install Manager อยู่แล้ว เปิด PowerShell แล้วพิมพ์ `py install 3.14` ได้เลย
3. เปิด PowerShell พิมพ์ `py -0` ต้องเห็นรุ่น 3.12 ถึง 3.14
4. **ก่อนแตก ZIP:** คลิกขวาที่ไฟล์ ZIP → Properties → ติ๊ก **Unblock** → OK (ถ้าไม่มีช่องนี้ ข้ามได้) ไม่อย่างนั้น Windows อาจเตือนตอนเปิด Start.bat
5. แตก ZIP ไว้บนไดรฟ์ในเครื่อง เช่น `D:\MTLineSticker` (ไม่ใช่ใน Google Drive / OneDrive และห้ามเปิดจากภายใน ZIP)
6. ดับเบิลคลิก **Start.bat** → กด Enter เพื่อติดตั้ง → รอ 5 ขั้น (ดาวน์โหลดราว 230 MB ใช้ 3–15 นาที) → โปรแกรมเปิดเอง และหน้าต่างดำปิดเอง
   ถ้าขึ้น "Windows protected your PC" ให้กด **More info → Run anyway**
7. ครั้งต่อไปดับเบิลคลิก Start.bat อย่างเดียว
8. กด F1 ในโปรแกรมเพื่อเปิดคู่มือ เริ่มที่ "เริ่มใช้งานเร็ว" ถ้าติดตั้งมีปัญหา ดู `docs\user\INSTALL_TH.md` หัวข้อ แก้ปัญหา

ถ้าติดตั้งไม่ผ่าน ให้ส่งไฟล์ในโฟลเดอร์ `logs\install-….log` กลับมา ถ้าโปรแกรมเปิดไม่ขึ้น ให้ส่ง `logs\desktop-….log` ล่าสุด
ถ้าโปรแกรมเปิดได้แต่มีปัญหา ให้เลือก ช่วยเหลือ → แจ้งปัญหา… → คัดลอกข้อความ แล้วส่งกลับมา
ถ้าต้องใช้ฟีเจอร์ที่เรียก OpenRouter ให้ผู้รับกด **ตั้งค่า OpenRouter…** ในโปรแกรม แล้วใส่ key ของผู้รับเอง

## 5. ส่งรุ่นใหม่ภายหลัง

ตั้งเวลาออกรุ่นใหม่ (ข้อ 2) แล้วสร้าง ZIP ใหม่ด้วยคำสั่งเดิม ผู้รับแตกทับโฟลเดอร์เดิมได้ (`.venv`, `.env`, `settings` และงานของผู้รับไม่อยู่ใน ZIP จึงไม่ถูกทับ) แล้วเปิด Start.bat ถ้าแพ็กเกจเปลี่ยน โปรแกรมจะถามให้ติดตั้งเพิ่มเอง
