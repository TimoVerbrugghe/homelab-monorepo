# Orbitals Recomp update and recovery

## Known installation

Baseline recorded on 2026-12-30: SteamMachine runs SteamOS on `Fremont`
(DMI product), with AMD Navi 33. Use key-based SSH from the MacBook:
`ssh deck@10.10.10.161`. There was no `SteamMachine` alias in its SSH config.

The installed release was **v0.2.2 stable**. Use
[Dimi-Sama/OrbitalsPCRecomp releases](https://github.com/Dimi-Sama/OrbitalsPCRecomp/releases),
which publish `OrbitalsPCRecomp-<ver>-linux-x64.tar.gz` and `SHA256SUMS.txt`.
Prefer the latest stable release unless a beta is requested. This installation
requires game version **1.0.5** (main build ID starts with `D6EFCC0A`).

| Path | Purpose |
| ---- | ------- |
| `/home/deck/Games/OrbitalsRecomp/OrbitalsPCRecomp-0.2.2/` | Installed kit |
| `/home/deck/Games/OrbitalsRecomp/play-orbitals.sh` | Steam target; execs the kit's `Orbitals-Launcher.sh --play --data /home/deck/Games/OrbitalsData "$@"` |
| `/home/deck/Games/OrbitalsRecomp/open-launcher.sh` | Desktop Mode Liftoff GUI; execs the kit's `Orbitals-Launcher.sh --data-dir /home/deck/Games/OrbitalsData/launcher --game-dir /home/deck/Games/OrbitalsData/games/Orbitals "$@"` |
| `/home/deck/Games/OrbitalsData/` | About 19 GB; keep separate from the kit |
| `OrbitalsData/games/Orbitals/` | Runtime, `Orbitals_code.so`, extracted `Orbitals_data/{exefs,romfs}` directories, and `.recomplauncher-build.json` |
| `OrbitalsData/launcher/` | Profiles, shader-cache, shader-prep, tools, and logs |
| `OrbitalsData/launcher/profiles/<profile-id>/save/user/` | `AutoSave` (progress) and `ProfileSave`; files start with `GVAS` |
| `OrbitalsData/launcher/profiles/<profile-id>/runs/<timestamp>/Orbitals.log` | Run log in the live `Orbitals` process's working directory |

Both wrappers hardcode the kit's versioned directory. The profile ID at the
baseline was `891e72056b724dcea7a096442dd9db8e`; confirm the active profile before
assuming that ID still applies. Profile settings were **Borderless**, **30
(async replay)**, **High**, **Portable**, and **1080p** TV resolution. The
launcher detects Steam Deck products `Jupiter` and `Galileo`, but not `Fremont`,
so a new profile can default to Windowed and 30 (reference). Recheck settings
after an update.

## Update without the original archive

The v0.2.2 `launcher/recomplauncher.py` indicates that a managed install
originally prepared from a NUP can run `--prepare` without `--game`: it reuses
the extracted data using `nup_base` from `.recomplauncher-build.json`. The
original NUP and RARs were deleted after installation and are not needed for this
path. **The update procedure itself has not been exercised.** Check the target
release's notes and launcher code before relying on this behavior.

1. Inspect the active kit, both wrapper targets, the game data and build
   metadata, and free space. Check for the `Orbitals` process and any preparation
   job, including `systemctl --user status orbitals-prepare.service`. If the
   game or a build is running, stop the update, not the process.
2. Read the upstream release notes between the installed and target versions.
   If already current, do not rebuild just to check. Confirm the new launcher
   supports archive-free preparation with the existing data.
3. Copy the full `launcher/profiles` tree to a private, timestamped directory
   outside the data root, compare the backup with the source, and note the
   settings and original wrapper targets. Steam Cloud was not configured.
   Do not publish saves, game assets, or generated libraries.
4. Download the matching Linux x64 tarball and `SHA256SUMS.txt` from the same
   official release. Require a matching SHA-256 for the exact archive before
   extracting it. Extract alongside the old kit under `~/Games/OrbitalsRecomp/`;
   do not overwrite the old kit.
5. Recheck that the game and build are idle. From the **new** kit directory on
   SteamMachine, start preparation as a detached user service so an SSH
   disconnect does not interrupt it. Use a fresh log for each attempt:

   ```bash
   log="$HOME/Games/OrbitalsRecomp/prepare-$(date +%Y%m%d-%H%M%S).log"
   systemd-run --user --collect --unit=orbitals-prepare --working-directory="$PWD" \
     --property="StandardOutput=append:$log" --property=StandardError=inherit \
     systemd-inhibit --what=sleep:idle ./Orbitals-Launcher.sh \
     --prepare --data /home/deck/Games/OrbitalsData --compiler clang --shaders
   ```

   Check the log for `progress 1.000 Ready to play` and confirm successful
   service completion (`journalctl --user -u orbitals-prepare.service`).
   Do not switch wrappers if preparation fails. Preparation updates the
   shared runtime: keeping the old kit alone is not a full rollback.
6. With the game still closed, change only the versioned kit path in **both**
   `play-orbitals.sh` and `open-launcher.sh`. Leave the Steam shortcut itself
   unchanged. With the user's knowledge, launch from Steam, check the title
   screen and expected save progress, and recheck profile settings. Keep the
   old kit until the new version is confirmed.

The original installation used the same detached and inhibited setup with
`./Orbitals-Launcher.sh --prepare --game <file.nup> --data /home/deck/Games/OrbitalsData --compiler clang --shaders`.
The NUP was a single v1 archive containing the base game and 1.0.5 update.
Compile and shader preparation took about 45–60 minutes; SSH connections
dropped during long waits.

Liftoff's in-app updater replaces kit files in place, so the folder name may no
longer match the installed version. For rollback, Liftoff's **Game Files →
Restore previous version** restores the previous runtime and code. Check that
the restored runtime matches the kit selected by both wrappers. Never restore
an older save over a newer one.

## Steam shortcut and artwork

Keep the existing **Orbitals** shortcut (app ID `3145557727`), with the quoted
`/home/deck/Games/OrbitalsRecomp/play-orbitals.sh` executable and
`/home/deck/Games/OrbitalsRecomp` start directory. Local artwork lives in
`artwork/` next to the wrappers (`capsule.png`, `wide.png`, `hero.png`,
`logo.png`, `icon.png`). SteamGridDB game ID: `5512618`; asset IDs: capsule
`843795`, wide `682370`, hero `191503`, logo `186395`, icon `94800`.

The shortcut was originally added without restarting Steam using its CEF
debugger on the machine's `127.0.0.1:8080`, reached by an SSH tunnel to a free
local port. In `SharedJSContext`, the methods were `SteamClient.Apps.AddShortcut`,
`SetShortcutName`, `SetShortcutExe`, `SetShortcutStartDir`, `SetShortcutIcon`,
and `SetCustomArtworkForApp` (types `0` capsule, `1` hero, `2` logo, `3` wide).
Python `websocket-client` used `suppress_origin=True`. This is recovery
context, not an update step. Do not expose the debugger on the network.

## Recover a disconnected P2 controller

Match the known symptom before trying the helper. `Orbitals.log` shows
`controllers: player 2 disconnected` and then `hid: ... keyboard and mouse are player 2 now`.
Steam/`virtualgamepadinfo` still sees the Xbox One S controller, but the
game's SDL sees only one joystick after reconnection. Power-cycling the pad
did not help in the observed incident.

With the user's go-ahead, put [the Bash helper](../scripts/fix-p2-controller.sh)
and [its GDB commands](../scripts/pad-reinit.gdb) side by side on SteamMachine.
Review both before running them with elevated privileges. Run from an
interactive terminal (for example via `ssh -t`), with the confirmed
`Orbitals` PID from `pgrep -n -x Orbitals`:

```bash
pid=$(pgrep -n -x Orbitals) && bash ./fix-p2-controller.sh "$pid"
```

The helper uses `/usr/bin/gdb` with a 90-second interrupt timeout. Sudo was
needed with `ptrace_scope=1`; let the user type their password into sudo
directly. Do not collect or store it or change `ptrace_scope`. GDB attaches,
loads `libSDL2` symbols, waits for `SDL_GameControllerUpdate`, and restarts
only the SDL game-controller subsystem. The one-second pause lets the
game's 500 ms rescan throttle expire so both pads can reopen in the same poll.

This worked once on v0.2.2 without restarting the game. The bundled `-p`
variant replaces the original PID-file attach and has not been tested on
SteamMachine. The game may freeze briefly, P1 is also reassigned briefly,
and both pads may show as `Steam Virtual Gamepad`, changing button icons.
Afterward, check the log for fresh `player 1:` and `player 2:` attachment
lines and `/proc/<Orbitals-PID>/status` for `TracerPid: 0`. If the helper
fails or times out, check the log and tracer status before doing anything
else; do not retry blindly or kill the game.
