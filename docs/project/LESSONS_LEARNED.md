# Lessons Learned — MT LINE Sticker Studio

## LL-2026-09-23-01: กรอบใหญ่บังกรอบย่อย ทำให้ชีต 4 ของ BIIIGBEE 03 เหลือ 9 ภาพ

### อาการและผลกระทบ
ชีตเป็นกริด 2 แถว × 5 คอลัมน์ มี 10 ภาพ แต่ Engine เดิมคืนกรอบเพียง 9 กรอบ ช่องขวาบนและขวาล่างถูกรวมเป็นกรอบสูงเดียว ระบบ Expected count = 10 จึงบล็อกชีตนี้ รอบทดสอบแรกได้ผลจากอีก 3 ชีตเท่านั้น (30 prepared + 30 cut) การบล็อกนี้เป็นพฤติกรรมที่ถูกต้อง ไม่ใช่เหตุให้ลด expected count เป็น 9

### สาเหตุที่พิสูจน์ได้
1. ขั้น contour detection พบทั้งกรอบครอบใหญ่ `(1708,5,419,729)` และกรอบย่อยที่ถูกต้อง `(1715,12,406,348)` กับ `(1715,378,406,349)` อยู่แล้ว กรอบย่อยทั้งสองมีคะแนนหลักฐานเส้นบน/ล่าง/ซ้าย/ขวาเท่ากับ 1.0 ทุกด้าน
2. ขั้นกรองผลเรียงพื้นที่จากใหญ่ไปเล็ก และทิ้งกรอบใดก็ตามที่อยู่ภายในกรอบที่เก็บแล้ว กฎนี้ช่วยตัดรายละเอียดซ้อนในภาพทั่วไป แต่กรณีนี้เก็บกรอบครอบ 2 ช่องก่อน แล้วทิ้งช่องจริงทั้งสอง
3. ตัวสำรอง projection ต้องจับคู่แนวเส้นจำนวนคู่และตรวจระยะสม่ำเสมอ ชีตนี้มีแนวตั้งที่ผ่านเกณฑ์ 11 ช่วง รวมแนวจากรายละเอียดภาพที่ x294–301 จึงปฏิเสธ grid fallback ตามกฎเดิม ไม่ใช่ปัญหา alpha decoding หรือขนาด canvas

หลักฐานเชิงตัวเลขก่อนแก้: `output/biiigbee03-detection-investigation/before-diagnostics.json` พิกัดข้างต้นใช้บันทึกเหตุการณ์เท่านั้น ไม่ได้ฝังในอัลกอริทึม

### วิธีแก้และเหตุผล
เพิ่มการแยกกรอบครอบกลุ่มออกจากกรอบสติกเกอร์ ก่อนขั้น containment suppression โดยยกเลิกกรอบใหญ่เฉพาะเมื่อ:

- มีกรอบย่อยที่ตรวจพบและมีหลักฐานเส้นครบ 4 ด้านอย่างน้อย 2 กรอบ
- กรอบย่อยไม่ซ้อนกัน เรียงแถวหรือคอลัมน์ มีขนาดและช่องว่างสอดคล้องกัน และกินพื้นที่รวมอย่างน้อย 75% ของกรอบใหญ่
- แต่ละกรอบย่อยมีกรอบข้างเคียงนอกกรอบใหญ่ที่ยืนยันขนาดและแนวแถว/คอลัมน์

ถ้าหลักฐานไม่ครบ ยังคงใช้พฤติกรรมอนุรักษ์เดิม ไม่สร้างกรอบจากจำนวนที่ผู้ใช้คาดหวัง ไม่ลดเกณฑ์เส้นทั่วทั้งระบบ และไม่ใช้ชื่อไฟล์หรือพิกัดเฉพาะตัวอย่าง ตัวอ่านลำดับภาพยังเรียงซ้ายไปขวา บนลงล่าง

แบบและเกณฑ์รับงาน: [FRAME_CONTAINER_RECOVERY.md](../architecture/FRAME_CONTAINER_RECOVERY.md)

### การป้องกันปัญหาซ้ำ
เพิ่ม synthetic regression ที่ทำให้อัลกอริทึมเดิมได้ 9 และแบบแก้ได้ 10 โดยไม่ใช้ภาพส่วนตัว รวม negative tests สำหรับกรอบซ้อนที่ไม่มีเพื่อนบ้าน กรอบที่ขนาดผิดกลุ่ม กรอบทับกัน และกรอบย่อยที่หลักฐานไม่ครบ เพิ่ม private fixture test แบบ opt-in ผ่าน `MT_BIIIGBEE03_FIXTURES`; ไม่บรรจุภาพของผู้ใช้ลง source installer

ผล focused regression: 41 passed, 4 skipped รวมการเปิด private fixture ของชุด 03 จริง ผล full regression หลังแก้: **184 passed, 4 skipped ใน 150.18 วินาที** สี่รายการที่ข้ามเป็น private fixture เก่าคนละชุด ไม่ใช่ชุด 03 ที่ใช้ตรวจรอบนี้

### บทเรียนที่นำไปใช้ต่อ
1. “กรอบอยู่ในกรอบ” ไม่เพียงพอที่จะตัดสินว่ากรอบย่อยเป็นรายละเอียดภาพ ต้องพิจารณาความสัมพันธ์กับช่องข้างเคียงด้วย
2. ตรวจและบันทึกจำนวนกรอบก่อนเรนเดอร์ทั้งชุด Expected count ทำหน้าที่ตรวจความผิดปกติ ไม่ควรใช้บังคับผลตรวจจับ
3. เพิ่มหลักฐานเฉพาะจุดก่อนลด threshold ทั้งระบบ เพราะ threshold ที่อ่อนลงอาจทำให้เสื้อ ตัวหนังสือ หรือวัตถุสี่เหลี่ยมกลายเป็นกรอบปลอม
4. เก็บการทำงานแบบเดิมไว้ใน regression เพื่อพิสูจน์ว่า test จำลองข้อผิดพลาดจริง ไม่ใช่เพียงทดสอบเส้นทางที่ผ่านอยู่แล้ว
5. จำนวนไฟล์ครบและ technical PASS ยังไม่รับรองว่าขอบสะอาด ต้องตรวจภาพจริงหลายพื้นหลังและระบุข้อจำกัดแยกจากผลตรวจจำนวน
6. รันทดลองลงโฟลเดอร์ใหม่ ตรวจ hash ต้นฉบับก่อน–หลัง และบันทึกสถานะจริงของไฟล์หลักฐานบน cloud drive แทนการถือว่าผลเก่ายังอยู่เสมอ

### ผลส่งออกและข้อจำกัด
ผลทดสอบใหม่อยู่ที่ `RESULT2/BIIIGBEE 03/verified-frame-recovery-20260923` มี 40 cut และ 40 prepared ขนาด 370×320; technical failures = 0; hash ต้นฉบับทั้ง 4 ไฟล์ก่อน–หลังตรงกัน Automated visual QA = PASS แต่สถานะรวมยัง REVIEW_REQUIRED จนกว่าจะตรวจรับภาพด้วยคน

ตรวจภาพรวม prepared ทั้ง 40 ภาพบนพื้นขาว/เขียวอ่อน/มืด และภาพที่เคยรวมกัน (35 และ 40) ที่ขนาดเต็มบนพื้นขาว/มาเจนตา/มืดแล้ว พบว่าทั้งสองภาพแยกครบ ไม่พบการตัดทับเนื้องานในจุดที่ตรวจ ผลกรอบ 3 ชีตแรกเหมือนเดิมทุกจุด เปลี่ยนเฉพาะชีตที่ 4

รายละเอียดการตรวจและข้อจำกัดบันทึกใน [STUDIO_QA_REPORT.md](STUDIO_QA_REPORT.md) วิธีนี้ยังไม่แก้กรอบที่ไม่มีเส้นจริงพอให้ตรวจ กรอบเดี่ยวที่ไม่มีเพื่อนบ้านยืนยัน หรือเศษขอบภาพ/รายละเอียดสีตกค้าง ไม่ใช่การรับรองว่าจะตัดทุกชีตได้ถูกต้องเสมอ

## LL-2026-09-24-02: BIIIGBEE 04 — จำนวนครบและ padding ผ่านยังไม่รับรองขอบสะอาด

ตรวจต้นฉบับจริง 4 ชีต ชีตละ 10 ภาพก่อนตั้ง expected count แล้วรันในโฟลเดอร์ใหม่ ได้ 40 natural cut และ 40 prepared 370×320; hash ต้นฉบับตรงกันทั้ง 4 ไฟล์ ตรวจพิกเซล natural กับ source crop หลัง alpha trim และ prepared กับ proportional fit ตรงกันทุกคู่ ระยะขอบจริงอย่างน้อย 10 px ทุกภาพ ไม่มีการแก้ engine เพื่อให้ผ่าน

ตัวตรวจ cyan spill รายงาน PASS แต่การตรวจเสริมพบ 29 ภาพมีพิกเซล alpha >24 แตะแนว crop จึงต้องแยกเศษสี/antialiasing ออกจากการตัดเนื้องาน ไม่ถือว่าทั้ง 29 ภาพเสีย ภาพ 29 มีขอบขาวทึบ 141 พิกเซลชิดขอบขวา แม้คอลัมน์ที่ถูกตัดทิ้งถัดไปไม่มี alpha >200 ก็ยังรับรองว่าไม่เฉือนขอบละเอียดไม่ได้ ภาพ 26/32 มีขอบสว่าง alpha ต่ำบางส่วนอยู่นอก crop ต้องบันทึกตามจริง ไม่เพิ่ม inset เพื่อซ่อนอาการ

บทเรียน: ตรวจจำนวนจากต้นฉบับก่อน ใช้ hash ยืนยันไฟล์และ mapping ทุกคู่ ตรวจ natural และ prepared แยกกัน ตรวจค่าพิกเซลทั้งสองด้านของแนว crop และรักษาสถานะ REVIEW_REQUIRED เมื่อหลักฐานไม่พอสำหรับการรับรองความสะอาดทั้งหมด งานตรวจครั้งนี้ผ่าน 63 tests และข้าม 5 private-fixture tests; ไม่ใช่ full suite ใหม่ ผลและข้อจำกัดทั้งหมดอยู่ใน STUDIO_QA_REPORT.md หยุดที่ชุด 04 ตามขอบเขต ไม่เริ่ม 05–07 และไม่สร้าง ZIP ใหม่

## LL-2026-09-24-03: ฝ้า alpha ต้องใช้พื้นที่เชื่อมต่อและตรวจเวอร์ชันต้นฉบับ

การมี alpha channel ไม่ยืนยันว่าพื้นหลังโปร่งใสสะอาด โหมด Auto เดิมตั้งใจรักษา alpha จึงไม่ควรเปลี่ยนให้ลบพิกเซลกึ่งโปร่งใสทั่วภาพ เพิ่มเครื่องมือแบบ opt-in โดยตรวจหลังครอปเฟรม ใช้พื้นที่ alpha ต่ำที่เชื่อมถึงขอบแบบ 4 ทิศ เว้น guard รอบเนื้องาน และเคารพ Protect ไม่มี opaque core ให้ข้าม ไม่เพิ่ม threshold อัตโนมัติ

พิกเซล alpha ต่ำอาจเป็นของตกแต่งจริง เงา หรือขอบ antialiasing จึงต้องเปรียบเทียบ source-coordinate และรายงานว่าฝ้าใน guard/ช่องปิดยังเหลือ การเปลี่ยนเฉพาะ alpha และยืนยันพิกเซลเหนือ threshold เท่าเดิมช่วยกำหนดขอบเขตความเสียหาย แต่ไม่ใช่หลักฐานว่า mask เลือกถูกความหมายทั้งหมด

ไฟล์ 05 ชื่อเดิมเปลี่ยนขนาดและ hash ระหว่างการตรวจครั้งแรกกับรอบพัฒนา โดยไม่มีคำสั่งเขียนต้นฉบับจากงานนี้ จึงต้องระบุว่า 16 คู่ผลทดสอบใหม่มาจากภาพแนบ 6 ช่องและไฟล์ 05 รุ่นปัจจุบัน 10 ช่อง ห้ามอ้างว่าซ่อมต้นฉบับฝ้ารุ่นแรกสำเร็จจากชื่อไฟล์เพียงอย่างเดียว หลักฐาน exact hash และจำนวนที่ลบจริงอยู่ใน QA และ verification.json

ผล full suite 202 passed/5 skipped; คงสถานะ REVIEW_REQUIRED ของภาพ ข้อจำกัดเรื่อง fringe งานสีเดียวกับกรอบที่เชื่อมติดกัน และการครอปเฉือนยังต้องตรวจแยก ไม่มีการสร้าง ZIP ใหม่หรือรันทดสอบทั้งชุด 05–07


## 2026-09-25 — Real 05–07 and rebuild

- A cyan/green edge detector can flag real blue clothing: map warning coordinates back to source before altering pixels. 05/23 has 89 such pixels; retain the automated warning and source-clipping limitation.
- All 120 correct output counts and exact pixel/fit parity do not establish perfect artistic edges. Review natural and prepared outputs on multiple backgrounds.
- Stage real processing locally while hashing cloud-backed previous outputs, then copy to new run folders and verify hashes. Never overwrite a release of the same version; use a new build directory and test extracted code, not the editable checkout.


## 2026-09-25 — Pen selection

Keep Bezier geometry headless and reuse selection/history semantics. Validate curves before checkpointing; active empty selections must keep blocking edits. Native screenshot verification is necessary because offscreen Qt may lack readable fonts. Clearly distinguish raster selection from persistent vector paths and from source-sheet Protect guidance.


Pen refinement: keep Polygon explicit so dragging does not accidentally introduce curvature. Use screen-space hit tolerance when zooming, preserve anchor handles during translation, isolate draft history from pixel history, and preserve draft across Pan only. Report local performance measurements with image size and scope.


## 2026-09-25 — Crop risk and persistent editing

- Opaque source pixels on both sides of a crop line establish a geometric intersection, not semantic damage. Frame ink may be responsible; do not auto-delete or auto-approve.
- Persist active-empty selection separately from no selection, otherwise reopening may accidentally unlock whole-image edits.
- Bind selection/path state to the exact revision and keep all companion files portable together. Reprocessing changes coordinates: retain old revisions instead of silently replaying masks.
- Test actual pixel mutations when testing hashes; writing the existing value is not tampering. Explicit UTF-8 file I/O avoids Windows default-codepage corruption.


## 2026-09-26 — Selection display and test skips

Render marching ants as a cached display overlay, not modified preview pixels. Stop animation when hidden. Explain private-fixture skips by exact test/reason and run available fixtures explicitly; never count skipped cases as passed. Explicit handle modes avoid claiming Photoshop parity where per-anchor smooth/corner semantics differ.


### BIIIGBEE 11 — faint lines on green proof
Check effective settings before changing algorithms: existing optional haze removal was off. Low alpha 1–11 dark source pixels can form visible straight lines. Guarded cleanup improves distant haze while intentionally retaining near-art pixels. A cyan-edge heuristic can flag illustrated book edges; retain the warning and inspect rather than erasing art or relaxing thresholds. Preserve prior manual revisions and explicitly state that a fresh source rerun does not replay them. Evidence: output/b11-fringe-20260926-093944.


### Edge review performance
Keep thresholds and pixel decisions fixed when vectorizing QA. Verify borders against a scalar oracle and actual output byte parity. Localize candidate pixels rather than auto-erasing colored artwork. Benchmark wall time and sampled process-tree resources separately; do not compare different output drives as a controlled speedup.

### LOVE LOVE NO.1 — interrupted frame side
A 4×2 sheet can have an intended cell whose border is interrupted where artwork touches the rule. Contour extraction may split that frame into partial bounding boxes, and a global projection may not have enough uninterrupted coverage to recover the full grid. A peer-consistent expected location is useful diagnostic evidence, but it is not enough by itself to publish a crop; require strong independent local side support and negative fixtures before adding recovery. Keep the intended count at 8 and let normal preflight block the incomplete result. Evidence: `output/love-love-frame-investigation-20261022/`.

### Interrupted frame rules and lattice recovery — 2026-10-23
If one frame border touches artwork, normal contour geometry may split while the frame's four sides remain visible. A lattice position is not sufficient to create a crop: corroborate it with at least three present orthogonal peers, consistent grid pitch and size, no overlap, and strong local ink on every side. Keep expected-count checks intact and preserve human boundary review because source artwork may already be clipped. Regression evidence: `output/love-love-frame-investigation-20261022/recovered-eight-20261023-01-verification/`.


FRAME-GAP safety UI: inferred frames are tagged in preflight and output JSON, with an explicit warning and purple dashed outline. `test_preflight_marks_inferred_frame_for_review` verifies the native dialog. Detection remains in the engine.

Final source/output evidence: `recovered-eight-20261023-03` per-sheet report marks frame 2 with `frame_inferred: true` and records inferred bounds `[485,6,464,401]`. Its PNGs match the visually reviewed earlier proof byte-for-byte. Final full regression: 264 passed/6 skipped; real-sheet + preflight tests: 9 passed. The source SHA still matches the original captured hash.

Batch callers must not discard detector uncertainty. Carry inferred-frame indices and review warnings through worker outcomes, manifests and saved job state; surface them in progress and selected sheet details. This keeps batch behavior as transparent as single-sheet preflight. Evidence: final real-sheet batch integration tests in `engine/tests/test_frame_gap_recovery.py`.
