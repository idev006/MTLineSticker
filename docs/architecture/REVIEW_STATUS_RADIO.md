# Sticker review status controls

## Decision

Replace the per-sticker review dropdown in the Batch workbench with three vertically stacked, native `QRadioButton` choices: `UNREVIEWED`, `NEEDS_FIX`, and `APPROVED`. Review is a single status, so visible mutually exclusive choices make the available states easier to scan than a closed dropdown and avoid the multi-selection meaning of checkboxes.

## Behavior contract

- A new result card starts at `UNREVIEWED`.
- Exactly one review state is selected at a time. Choosing `UNREVIEWED` clears the stored review through the existing project API.
- State changes continue through `BatchProject.set_review`; project persistence and the reviewed-export approval gate are unchanged.
- Changing one card's status must not recreate result cards, reset proof background overrides, or move the user's review position.
- The review group and each choice expose accessible names and explanatory tooltips.
- Controls use the platform's native Qt style and palette.

## Verification

UI regression checks visible exclusive choices, the initial state, emitted state values, and silent state restoration. Existing export and batch-project tests retain coverage of project state and the approval gate.
