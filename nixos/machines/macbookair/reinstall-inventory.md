# MacBook Air reinstall inventory

Snapshot of the Mac on 2026-12-12, compared with this directory's Nix
configuration. This is a supplement to [apps.nix](apps.nix), not a complete
list of everything to reinstall. [shell.nix](shell.nix) contains shell aliases,
and [system-settings.nix](system-settings.nix) contains macOS preferences and
Touch ID for sudo. These settings will not be applied automatically without
nix-darwin.

An application being present does not necessarily mean it was installed
manually or is still needed. Review this snapshot before reinstalling.

## Additional applications

These were present in `/Applications` but are not listed in `apps.nix`:

| Application | Observed source or notes |
| --- | --- |
| Alertus Desktop | Enterprise software; check with your organization |
| Azure VPN Client | Mac App Store, ID `1553936137` |
| Finamp | App bundle present; installation source not verified |
| GitHub Copilot | Separate from Microsoft Copilot, which is already in `apps.nix` |
| Global Secure Access Client | Enterprise software; check with your organization |
| Itsytv | App bundle present; installation source not verified |
| Microsoft Defender | Enterprise software; check with your organization |
| Mole | App bundle and command-line executable present |
| msxi-snap | App bundle present; installation source not verified |
| Neptune | Wrapped app bundle present; installation source not verified |
| Steam | App bundle present; installation source not verified |

The following Microsoft Edge web apps were present under
`~/Applications/Edge Apps.localized`: Microsoft Loop, Nebula, Outlook
(Personal), Outlook (Work), and YouTube. Recreate them in Edge if wanted.

## Additional development tools

These were observed outside the Nix package lists:

- `specify-cli` is installed as a `uv` tool. `uv` itself is in `apps.nix`;
  install it separately if using this tool without Nix.
- `gopls` and `wails3` are present in `~/go/bin`.
- `/usr/local/bin` contains `container`, `container-apiserver`, `copilot`,
  `mo`, `mole`, `portainer-mcp`, and `truenas-mcp`. Their installation sources
  were not established; verify which are still needed and how to reinstall
  them. `copilot` is distinct from the GitHub Copilot desktop app.
- Xcode Command Line Tools are installed. `apps.nix` lists Xcode itself, but
  the Xcode app was not observed in the application directories checked.

## Credential backup inventory

Securely back up or confirm recovery of SSH keys, Kubernetes and Talos
configurations, certificates, VPN profiles, passkeys, authentication methods,
and app licenses. Do not commit credentials to this repository.

The backup destination is `smb://TheFactory._smb._tcp.local/secrets`.
Existing files must not be overwritten; differing local configurations belong
in MacBook-specific subdirectories.

On 2026-12-12, 14 local files were copied to the share and verified against
their sources by SHA-256. None had an identical existing backup; existing
Kubernetes and Talos configurations were preserved.

| Local inventory | Backup location within the share | Result |
| --- | --- | --- |
| `~/.ssh/`: four private/public key pairs, SSH config, two known-host files | `ssh/macbookair/` | 11 files copied |
| `~/.kube/config` | `kubernetes/macbookair/config` | Copied |
| `~/.talos/config` and `config.renewed` | `talos/macbookair/` | Both copied |
| Exported certificates and VPN profiles | None copied | No matching exports found in the credential folders or Desktop, Documents and Downloads locations checked |
| Azure VPN Client profiles | Not backed up | macOS denied access to the app's protected storage |
| Keychain certificates, passkeys, other authentication methods and app licenses | Not exported or inventoried | Confirm sync/recovery or export through the owning app before erasing |

Backup files contain credentials. Their protection depends on the secrets
share's server-side permissions. After restoring SSH private keys, set their
local permissions to `600`.

This inventory covers application folders, Homebrew, App Store listings, a
selection of developer tool locations, and credential file locations.
It does not prove that every installed app, package, setting, background
service, or piece of data has been found.
