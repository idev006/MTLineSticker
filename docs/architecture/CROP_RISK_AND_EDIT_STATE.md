# Crop risk and persistent editing state

2026-09-25. Scope: first two recommended priorities. WIP 1 implementation sequence.

Crop risk is a read-only alpha diagnostic in original sheet coordinates. For RGBA, mark crop-edge pixels alpha >200, record whether immediate outside pixels are also >200, and whether the crop touches the source image boundary. No inference that opaque pixels are definitely artwork rather than frame, and no automatic deletion/count adjustment. RGB inputs are indeterminate. Expose warnings and toggleable magenta segments in sheet inspection and single preview; persist report in engine output. Cropped-away artwork cannot be reconstructed. Geometry without alpha contrast is not proof of cleanliness.

Editor state: each new revision stores schema/version, output hash, dimensions, original hash, raster selection PNG/hash, feather/active flag and editable latest Pen path. Existing alpha mask/original are retained. Never overwrite inputs. Reopening validates hashes and geometry; incompatible/tampered state is rejected rather than applied to different pixels. Save path/mask can create a revision without pixel edits. Re-edit stored path is explicit; no automatic mask replay after source reprocessing or resizing. Previous revision remains accessible through existing history. Draft gestures remain separate from pixel undo.

Acceptance: analytical clipping fixtures incl RGB/transparent/frame false positives; report/UI parity and overlays; Pen+mask save/reopen/edit roundtrip; empty active selection preserved; hash mismatch rejected; moved revision folder portable; legacy revisions supported; project history retained; native UI checked; full regression; paired docs. No ZIP rebuild unless requested.
