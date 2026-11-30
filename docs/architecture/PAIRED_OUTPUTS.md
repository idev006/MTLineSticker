# Paired sticker outputs and revision lifecycle

Status: CURRENT. Owner: image engine + batch project + review/export.

Every line-sticker frame has one logical revision with two files:

- `cut_output`: processed transparent artwork at its natural alpha-bounds size.
- `prepared_output`: the same revision fitted proportionally and centered on the configured canvas, normally 370×320 with 10 px minimum padding.

`SheetJob.outputs` stores prepared files used by technical validation and review. `SheetJob.cut_outputs` stores the paired natural-size files in the same frame order. Pair state is `SYNCED` only when counts match and every referenced file exists. Legacy projects without `cut_outputs` load as `UNSYNCED`; they must be reprocessed before reviewed export.

```mermaid
sequenceDiagram
    participant U as User
    participant E as Engine
    participant P as BatchProject
    participant R as Review export
    U->>E: Run sheet / reprocess sticker
    E->>E: detect → remove frame/background → alpha trim
    E-->>P: cut artwork + prepared 370×320
    P->>P: replace both references and invalidate review
    U->>P: Edit prepared pixels
    P->>P: save immutable prepared revision
    P->>P: derive alpha-trimmed cut revision + pair.json
    P->>P: invalidate review for this frame
    U->>P: Approve paired revision
    P->>R: prepared + cut hashes
    R-->>U: reviewed/stickers-370x320 + reviewed/stickers-cut
```

Full processing and single-sticker reprocessing use the pre-resize artwork as the cut file. The current pixel editor operates on the prepared canvas; after save, the cut counterpart is deterministically derived by trimming transparent outer space from that edited revision. `pair.json` records both paths and SHA-256 hashes. A later editor iteration may make cut artwork the primary editing surface, but it must preserve this two-file contract.

Reviewed export is blocked when a pair is missing or unsynchronized. It copies both files into a new immutable collection and verifies both hashes during copy. A manual edit, engine setting change or reprocess invalidates the affected approval.

Acceptance evidence: full run creates equal prepared/cut counts; individual reprocess changes only the selected pair; manual editing creates `pair.json`; project save/load preserves both paths; legacy projects load safely as unsynchronized; Results UI switches between both sets; reviewed export contains both directories.
