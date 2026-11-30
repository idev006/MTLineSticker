# Edge review and performance evidence

Scope: read-only localization of the existing cyan-edge heuristic and measured performance. No automatic deletion, no threshold relaxation, no source edits. Preserve engines/UI separation.

1. Headless diagnostic returns exact candidate/strong masks and counts using the existing alpha/color thresholds. Vectorize the 5x5 transparency-neighborhood test; regression against a scalar reference including image boundaries. Export coordinates in PNG pixel space.
2. Preview adds optional magenta candidate overlay and focus control on current result only. Hide overlay while showing previous result. Overlay never changes image data. Warnings explain that artwork may trigger them. User can use existing Edit image tools after locating a point.
3. QA reports include bounding coordinates for candidate pixels. Separate inspection evidence from acceptance.
4. Benchmark CLI runs an explicit source folder non-recursively into a new destination; record wall/stage time, sampled process-tree peak RSS and cumulative CPU seconds. Sampling can miss short-lived workers; report interval and limits. Optional psutil dependency only for benchmark. Hash inputs before/after; run real B11 only in a fresh local output, no existing outputs overwritten.
5. Test parity, read-only UI behavior, real source audit; update Thai Markdown and HTML manuals, Kanban and QA. Do not rebuild ZIP without request.
