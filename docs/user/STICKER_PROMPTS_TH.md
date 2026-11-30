# ตัวอย่างพรอมป์ต์สร้าง Sticker Sheet ให้ตัดง่าย

## หลักสำคัญ
ตัวตรวจกรอบปัจจุบันค้นกรอบเข้ม แต่ละกรอบควรกว้างอย่างน้อย 200 px สูงอย่างน้อย 150 px และมีพื้นที่ไม่น้อยกว่า 30,000 px² อัตราส่วนกว้าง/สูงอยู่ระหว่าง 0.55–1.20
ใช้กรอบแยกกัน ไม่มีเส้นตารางร่วมและไม่มีกรอบใหญ่รอบชีต กรอบสีดำต่อเนื่องหนา 3–4 px ช่องว่างอย่างน้อย 24 px
ตัวอย่างด้านล่างใช้ 4 ช่องเพื่อให้โมเดลสร้างภาพควบคุมตำแหน่งง่ายขึ้น หากต้องการหลายภาพให้สร้างหลายชีตแล้วใช้ batch
พื้นต้องสีเรียบเหมือนกันทั้งช่องรวมถึงช่องระหว่างแขนกับตัว ห้าม glow เงาตกลงพื้น หรือ gradient เลือกสีพื้นไม่ซ้ำกับชิ้นงาน
เส้นขาวรอบตัวละครช่วยแยกสี แต่ควรเป็นสีขาวทึบคม ไม่มีขอบสีพื้นสะท้อน ไม่รับประกันว่า AI จะทำตามพิกเซลตรงทุกค่า ให้ตรวจภาพก่อนใช้

## ตัวอย่าง 1 — ชุดแอดมิน 4 ท่าบนพื้นมาเจนตา
คัดลอกข้อความภาษาอังกฤษนี้แล้วเปลี่ยนคำอธิบายตัวละครตามต้องการ:

Create a production sticker sheet, PNG, exactly 1024 x 1024 pixels. Arrange exactly four independent rectangular black frames in a 2 by 2 grid. Each frame is approximately 460 x 460 pixels. Use separate closed frames, 3–4 pixels thick, with clear gutters of at least 24 pixels and outer margins. No shared grid lines and no outer border surrounding the whole sheet.
Inside each frame place one complete cute Thai office administrator character, consistent face and outfit across all four images. Poses in reading order: friendly greeting, thumbs up, working on a laptop, thank-you gesture. No text, no numbers, no labels.
Use a perfectly flat solid magenta background (#FF00FF) across the entire sheet and inside every enclosed gap between arms, body and props. Do not use magenta or pink anywhere in the character or props. Give each character and its props a clean opaque white outline. Leave at least 30 pixels of clear background between all artwork and the black frame. Keep every hand, hair strand, prop and white outline fully inside its frame.
Crisp flat-color illustration, clean boundaries, no cast shadow on the background, no glow, no texture or gradient on the background, no translucent decorative effects, no colored fringe, no overlapping frames, no cropped characters, no watermark.

## ตัวอย่าง 2 — ตัวละครชมพู ใช้พื้นเขียว
ใช้พรอมป์ต์ตัวอย่าง 1 แล้วแทนย่อหน้าพื้นหลังด้วย:
Use a perfectly flat solid bright green background (#00FF00), including enclosed gaps. The character is a cheerful pink animal with navy accessories. Do not use green, lime or yellow-green in any foreground element. Use a crisp opaque white outline and keep every sticker at least 30 pixels away from its separate black frame.

## ตัวอย่าง 3 — มีข้อความภาษาไทย
เพิ่มข้อความต่อไปนี้ในตัวอย่าง 1 แทน No text:
Include exactly one short Thai phrase in each frame, in reading order: “สวัสดี”, “รับทราบ”, “กำลังทำ”, “ขอบคุณ”. Use large, legible dark lettering with an opaque white outline. Keep the text and character grouped inside the same frame, with generous empty background around them. Do not add any other text or frame numbers.
ตรวจสะกดภาษาไทยทุกคำด้วยตา หากผิดควรแก้ข้อความในเครื่องมือออกแบบหรือสร้างใหม่ อย่าใช้จำนวน tests ของโปรแกรมเป็นตัวรับรองความถูกต้องของข้อความ

## เช็กลิสต์ก่อนนำเข้า
มี 4 กรอบครบและไม่แตะกันหรือไม่? ไม่มีกรอบใหญ่รอบชีตใช่หรือไม่? สีพื้นเรียบและต่างจาก foreground หรือไม่? งานไม่ชนกรอบและรายละเอียดไม่ถูกตัดหรือไม่? ช่องระหว่างแขน/ตัวเป็นสีพื้นเดียวกันหรือไม่?
หากเส้นกรอบหายหรือเอียงมาก ให้แก้ชีตหรือสร้างใหม่ก่อนประมวลผล หากมีขอบสีตกค้างให้เลือกสีพื้นรายชีตแล้ว Preview; ช่องปิดที่ยังค้างใช้ Edit image → Remove background
พรอมป์ต์เหล่านี้ช่วยจัดโครงสร้างภาพให้เหมาะกับ engine ไม่ใช่ข้อรับประกันผล AI และไม่ใช่การรับรองผ่าน LINE
