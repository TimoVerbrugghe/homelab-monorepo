# Update workflow

Use the configured `SteamMachine` SSH alias and the public
`Hexveil404/PokeZ-ARecomp` GitHub releases. Do not use the TimoVerbrugghe fork,
`peiikai/LASRecomp` (a different game), a prerelease, or a Windows build through
Proton.

1. Inspect the machine read-only first. Confirm the architecture, free space,
   current AppImage version/target, launcher paths, and data root. The stable
   binary path is `/home/deck/Applications/ZA-Recomp/ZA-Recomp.AppImage`; the
   versioned images are kept in the same directory. The old v0.1.13 Steam
   target is a compatibility symlink to the stable path. Keep it: changing the
   Steam target or rewriting Steam's live `shortcuts.vdf` can disrupt its
   shortcut ID, artwork, or controller configuration.
   `/home/deck/.local/share/zarecomp` currently resolves to
   `/home/deck/.local/share/lasrecomp`. Confirm this and the nonempty
   `save/save_0/main` rather than guessing or initializing a new data root.
   Stop if the game or a game-code build is running; never quit it on the
   user's behalf.
2. Resolve `gh api repos/Hexveil404/PokeZ-ARecomp/releases/latest` fresh each
   time. If already on that release, report no change. Read every stable
   release's notes after the installed version, paginating as needed. Check for
   data-layout or settings changes, required rebuilds and first-boot shader
   preparation. The latest release's “no rebuild” note may refer only to its
   immediate predecessor. Release notes may include a
   `<!-- zarecomp-gamelib: ... -->` marker, but the Linux library ID can differ
   because of build flags; the official AppImage's build check is authoritative.
3. Before changing the active install, make a private timestamped backup outside
   the game root in `~/.local/share/za-recomp-backups/`. Copy the complete
   `save/` tree and `larecomp.ini`, and preserve the current AppImage target and
   any generated game library and ID that will be replaced. Recursively compare
   the save backup with the source. When running on the Mac with the configured
   alias, also copy the save to a private timestamped directory under
   `~/Library/Application Support/ZA Recomp Backups/` and verify file hashes
   against the SteamMachine copy. Do not commit, attach, publish, or send saves,
   game assets, keys, or generated libraries to an external service.
4. Stage the official `linux-x86_64.AppImage` in a private directory on
   SteamMachine. Require a matching SHA-256 from the release asset metadata or a
   publisher-supplied checksum before executing it. Do not overwrite the current
   AppImage. Check that the release still supports headless preparation: v0.1.28
   accepts `--prepare` with no `--game` to validate/recompile retained
   `extracted/` data. Use a separate data root (`LARECOMP_DATA_ROOT`) with an
   independent copy of the active extracted files, settings and any mods that
   affect the build. Do not pass an import source or put the live save in the
   staging root. Require a successful exit and `progress 1 Game ready` (look in
   the staging root's `lasrecomp.log` if stdout is empty); do not activate an
   AppImage that failed preparation. If the interface has changed, verify the
   supported alternative instead of assuming that `--play` will rebuild.
5. Once prepared, check again that the game is closed and the live save still
   matches a verified backup. Put the checked AppImage at its versioned path and
   switch the stable symlink atomically. If the game library changed, install
   the staged library and ID into `extracted/` with the old pair kept for
   rollback. Leave the live saves, game dumps, mods and settings in place. Keep
   the desktop launcher, Steam shortcut/launch options and controller settings
   working. Keep the previous AppImage and library/ID together until the new
   version is confirmed.
6. Verify the active Steam and desktop targets resolve to the checked binary, the
   installed library has the prepared ID, and the live save still matches the
   backup. If anything fails after switching, restore the previous AppImage
   target and its matching library pair; do not overwrite a newer live save with
   an older backup. Report the installed version, whether code was rebuilt,
   backup location, and whether gameplay was actually tested. Do not start a
   graphical test window without warning the user first.
