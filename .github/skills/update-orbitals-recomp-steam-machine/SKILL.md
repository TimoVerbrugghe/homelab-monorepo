---
name: update-orbitals-recomp-steam-machine
description: 'Update Orbitals PC Recomp / Liftoff on SteamMachine while preserving the Steam shortcut. Use when asked to update Orbitals or Liftoff Recomp, or to locate or back up Orbitals saves.'
---

# Maintain Orbitals Recomp on SteamMachine

Follow the [update workflow](./references/update-workflow.md) for the install
layout, saves, release updates, and rollback.

## Gotchas

- **Never update while Orbitals or a preparation job is running.** Do not quit
  the game on the user's behalf. Use the existing SSH key; do not collect credentials.
- **Back up and verify `launcher/profiles` before changing anything.** Steam
  Cloud was not configured. Never overwrite a newer save during rollback.
- **Keep the Steam shortcut unchanged.** For a side-by-side update, switch both
  wrapper scripts only after preparation succeeds; keep the old kit.
- **Verify the new release still supports reusing extracted game data.** The
  update without the original archive was inferred from v0.2.2 code, not tested.
