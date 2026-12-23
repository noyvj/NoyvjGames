# Notes: station-medic

## Owner decisions (answered 2026-12-23)

The owner answered these on the ideas sheet; "yes" means the recommended answer is accepted.

- **Sm1** Station Medic: you asked for the condition sheet to open by pulling down (R4-SMMO-4); I built a fixed "Condition Sheet" tab that opens by tap or by dragging up, because a pull-down clashes with the browser's pull-to-refresh. Is the tab enough?
  Decision: yes. Say "no" and I will try a pull-down gesture anyway.
- **Sm2** Station Medic: Z is now a free single-step undo on a keyboard (separate from Restore); should it also get a button on the phone layout?
  Decision: yes, a small Undo button next to Restore. Say "no" to keep it keyboard-only.
- **Sm3** Station Medic: borrowing a supply (R4-SMMO-8) opens the shared centred confirm after you press and hold a shelf. Do you want a bottom sheet instead?
  Decision: no, the shared confirm is fine. Say "yes" for a bottom sheet.
- FY-D2 (2026-12-24): the Undo last action button (`#undo-button`, `station-medic-undo`) sits before Restore in `.shift-buttons`; it sends the same `undo` action as Z. It lives in the stage, so it needs no pc-config entry.
