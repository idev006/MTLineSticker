MT LINE Sticker Studio — Developer: MT
Version 0.3.1 — rebuild 2026-09-26
รวม Pen/Polygon/Bezier, selection path, guarded alpha haze cleanup และไฮไลต์ขอบน่าสงสัยใน Preview
ตรวจภาพก่อนนำไปใช้จริง โดยเฉพาะ fringe และงานที่ชิดขอบต้นฉบับ

ครั้งแรก: ติดตั้ง Python Install Manager ให้ใช้งานคำสั่ง py ได้ และเชื่อมต่ออินเทอร์เน็ต
ตรวจด้วย py list; ถ้ายังไม่มี runtime ให้ใช้ py install 3.14 (ต้องเป็น 64-bit Python 3.11+)
1. แตก ZIP ทั้งหมดไว้ในโฟลเดอร์ที่เขียนได้
2. ดับเบิลคลิก Install.bat และรอ Setup complete
3. ดับเบิลคลิก Start.bat เพื่อเปิดโปรแกรม

ครั้งต่อไปเปิด Start.bat ได้เลย
คู่มือภาษาไทย: เมนู Help หรือกด F1
ตัวอย่างพรอมป์ต์: Help → ตัวอย่างพรอมป์ต์ Sticker Sheet
Batch processing: Add files / Add folder แล้ว Run selected / Run all

ตัวช่วยสำหรับผู้พัฒนาอยู่ใน tools\launchers
ชุดนี้ติดตั้ง dependencies ออนไลน์ ไม่ใช่ EXE แบบออฟไลน์

Version 0.3.1
พาธทั้งหมดคำนวณจากโฟลเดอร์ที่แตกไฟล์ ไม่ผูกกับไดรฟ์ F: หรือ G:
แตก ZIP ก่อนกด Install.bat; ใช้โฟลเดอร์ที่มีสิทธิ์เขียนและไม่ต้อง Run as administrator
ตัวติดตั้งสร้าง .venv ใหม่และดาวน์โหลด dependencies จากอินเทอร์เน็ต
เมื่อต้องการย้ายไปอีกเครื่อง ให้แตก ZIP แล้ว Install ใหม่ ห้ามคัดลอก .venv ข้ามเครื่อง
หากย้ายโฟลเดอร์หลังติดตั้ง ให้สร้างการติดตั้งใหม่จาก ZIP ณ ตำแหน่งปลายทาง
ตรวจสอบอัตโนมัติ: Start.bat -SmokeTest -NoPause เปิดหน้าต่างทดสอบแล้วปิดเอง

ตัวเลขของค่าตั้งและผลคำนวณในโปรแกรมแสดง 0-9 ไม่ใช้เลขไทย/อาหรับตาม locale ของ OS
ข้อความหรือเลขที่อยู่ในภาพต้นฉบับและชื่อไฟล์ของผู้ใช้ยังคงเดิม
ตัวติดตั้งตรวจหา py.exe ที่รองรับ Python Install Manager จริง ไม่ fallback ไป python.exe
หาก py รุ่นเก่าบัง Install Manager ให้แก้ app execution aliases หรือใช้คำแนะนำจาก py install --configure
Resource ใช้ PathManager อ้างอิงจากตำแหน่งโปรแกรม ไม่ฝังพาธเครื่องผู้พัฒนา
ชุด BAT นี้สำหรับ Windows เท่านั้น แม้ส่วน Python ใช้ pathlib เพื่อรองรับพาธข้าม OS
