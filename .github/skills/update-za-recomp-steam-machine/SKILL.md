---
name: update-za-recomp-steam-machine
description: 'Update Pokémon Legends Z-A Recomp on SteamMachine over SSH using the latest stable official AppImage. Use when asked to update ZA Recomp while preserving saves and the Steam shortcut.'
license: Complete terms in LICENSE.txt
---

# Update ZA Recomp on SteamMachine

Use the configured `SteamMachine` SSH alias and follow the complete
[update workflow](./references/update-workflow.md). It covers inspecting the
install, checking official release notes, backing up, staging and preparing the
AppImage, activation, verification, and rollback.

## Gotchas

- **Never update while the game or a game-code build is running.** Do not quit
  it on the user's behalf.
- **Keep the Steam shortcut and compatibility symlink intact.** Rewriting
  Steam's live `shortcuts.vdf` or changing the target can disrupt the shortcut
  ID, artwork, and controller configuration.
- **Verify backups and the official AppImage checksum before activation.**
  Prepare the new version in an isolated data root without the live save.
- **Never publish saves, game assets, keys, or generated libraries.** Keep
  backups private and do not attach them or send them to an external service.
- **Do not overwrite a newer live save during rollback.** Retain the previous
  AppImage and matching game library until the new version is confirmed.
