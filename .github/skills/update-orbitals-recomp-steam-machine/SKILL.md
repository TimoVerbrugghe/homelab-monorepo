---
name: update-orbitals-recomp-steam-machine
description: 'Update Orbitals PC Recomp / Liftoff on SteamMachine, back up or locate Orbitals saves, and diagnose or recover an Orbitals P2 controller disconnected from the game.'
license: Apache-2.0
---

# Maintain Orbitals Recomp on SteamMachine

Follow the [update and recovery workflow](./references/update-workflow.md) for
the install layout, saves, release updates, and controller diagnosis.

## Gotchas

- **Never update while Orbitals or a preparation job is running.** Do not quit
  the game on the user's behalf. Use the existing SSH key; do not collect credentials.
- **Back up and verify `launcher/profiles` before changing anything.** Steam
  Cloud was not configured. Never overwrite a newer save during rollback.
- **Keep the Steam shortcut unchanged.** For a side-by-side update, switch both
  wrapper scripts only after preparation succeeds; keep the old kit.
- **Verify the new release still supports reusing extracted game data.** The
  update without the original archive was inferred from v0.2.2 code, not tested.
- **Treat live controller recovery as a last resort.** The
  [controller helper](./scripts/fix-p2-controller.sh) briefly pauses the game and
  affects both players. Get the user's go-ahead and let them enter sudo
  credentials directly at the terminal if prompted.
