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
| ArtCraft Launcher | Standalone app; installation source not verified |
| Azure VPN Client | Mac App Store, ID `1553936137` |
| Finamp | App bundle present; installation source not verified |
| GIMP | Homebrew cask `gimp` |
| GitHub Copilot | Separate from Microsoft Copilot, which is already in `apps.nix` |
| Global Secure Access Client | Enterprise software; check with your organization |
| Itsytv | App bundle present; installation source not verified |
| JellyBox | Mac App Store, ID `6469732117` |
| Manet | Mac App Store, ID `6470928235` |
| Microsoft Defender | Enterprise software; check with your organization |
| MirrorCast | App bundle present; installation source not verified |
| Mole | App bundle and command-line executable present |
| msxi-snap | App bundle present; installation source not verified |
| Neptune | Wrapped app bundle present; installation source not verified |
| OrbStack | Homebrew cask `orbstack`; provides Docker and OrbStack CLI links |
| RemoveMacAI | App bundle present; installation source not verified |
| Steam | App bundle present; installation source not verified |
| TestFlight | Mac App Store, ID `899247664` |
| VR CyberDeck | App bundle present; installation source not verified |

Jabra Firmware Update and Logi Tune are also present. Jabra Direct is already
listed in `apps.nix`; Logi Tune is not. Plexamp, Pushover and PS Remote Play
are present and mentioned in comments in `apps.nix`, but those comments do not
install them. `apps.nix` similarly notes that Tailscale should be installed
through the App Store or downloaded manually.

The following Microsoft Edge web apps were present under
`~/Applications/Edge Apps.localized`: Microsoft Loop, Nebula, Outlook
(Personal), Outlook (Work), and YouTube. Recreate them in Edge if wanted.

## Additional development tools

These were observed outside the Nix package lists:

- Homebrew formulae explicitly installed: `bitwarden-cli`, `ffmpeg`, `go`,
  `markdownlint-cli`, `openjdk@17`, `shellcheck`, `unar`, and `whisper-cpp`.
  `baobab`, `bat`, and `mas` are already in `apps.nix`.
- Homebrew cask: `android-commandlinetools`, in addition to the application
  casks above.
- `specify-cli` is installed as a `uv` tool. `uv` itself is in `apps.nix`;
  install it separately if using this tool without Nix.
- `gopls` and `wails3` are present in `~/go/bin`.
- `/usr/local/bin` contains `container`, `container-apiserver`, `copilot`,
  `mo`, `mole`, `portainer-mcp`, and `truenas-mcp`. Their installation sources
  were not established; verify which are still needed and how to reinstall
  them. `copilot` is distinct from the GitHub Copilot desktop app.
- Xcode Command Line Tools are installed. `apps.nix` lists Xcode itself, but
  the Xcode app was not observed in the application directories checked.

The following VS Code extensions were installed in the active profile:

```text
arrterian.nix-env-selector
bbenoist.nix
christian-kohler.npm-intellisense
coolbear.systemd-unit-file
davidanson.vscode-markdownlint
docker.docker
dotjoshjohnson.xml
github.remotehub
github.vscode-github-actions
github.vscode-pull-request-github
golang.go
hashicorp.hcl
hashicorp.terraform
hediet.vscode-drawio
irongeek.vscode-env
jnoortheen.nix-ide
mechatroner.rainbow-csv
microsoft.agency
mkhl.direnv
ms-azuretools.azure-dev
ms-azuretools.vscode-azure-github-copilot
ms-azuretools.vscode-azure-mcp-server
ms-azuretools.vscode-azureappservice
ms-azuretools.vscode-azurecontainerapps
ms-azuretools.vscode-azurefunctions
ms-azuretools.vscode-azureresourcegroups
ms-azuretools.vscode-azurestaticwebapps
ms-azuretools.vscode-azurestorage
ms-azuretools.vscode-azurevirtualmachines
ms-azuretools.vscode-bicep
ms-azuretools.vscode-containers
ms-azuretools.vscode-cosmosdb
ms-azuretools.vscode-docker
ms-dotnettools.upgrade-agent
ms-dotnettools.vscode-dotnet-runtime
ms-kubernetes-tools.vscode-kubernetes-tools
ms-mssql.data-workspace-vscode
ms-mssql.mssql
ms-mssql.sql-bindings-vscode
ms-mssql.sql-database-projects-vscode
ms-python.debugpy
ms-python.isort
ms-python.python
ms-python.vscode-pylance
ms-python.vscode-python-envs
ms-vscode-remote.remote-containers
ms-vscode-remote.remote-ssh
ms-vscode-remote.remote-ssh-edit
ms-vscode-remote.remote-wsl
ms-vscode-remote.vscode-remote-extensionpack
ms-vscode.azure-repos
ms-vscode.azurecli
ms-vscode.powershell
ms-vscode.remote-explorer
ms-vscode.remote-repositories
ms-vscode.remote-server
ms-vscode.vscode-chat-customizations-evaluations
ms-vscode.vscode-node-azure-pack
ms-windows-ai-studio.windows-ai-studio
mtxr.sqltools
pinage404.nix-extension-pack
pkief.material-icon-theme
redhat.ansible
redhat.java
redhat.vscode-yaml
shaimendel.kubernetesapply
tailscale.vscode-tailscale
tamasfe.even-better-toml
tommasov.hosts
tomoki1207.pdf
vscjava.migrate-java-to-azure
vscjava.vscode-gradle
vscjava.vscode-java-debug
vscjava.vscode-java-dependency
vscjava.vscode-java-pack
vscjava.vscode-java-test
vscjava.vscode-maven
xshrim.txt-syntax
```

## Before erasing the Mac

- Verify a restorable backup of personal files and application data. In
  particular, check browser profiles and bookmarks, VS Code settings, local
  repositories and uncommitted changes, OrbStack data, and Steam game saves.
- Securely back up or confirm recovery of SSH keys, Kubernetes and Talos
  configurations, certificates, VPN profiles, passkeys, authentication
  methods, and app licenses. Do not commit credentials to this repository.
- Review the WhatsApp MCP user LaunchAgents
  (`com.whatsapp-mcp.bridge` and `com.whatsapp-mcp.bridge-monitor`) and their
  backing scripts and state if the bridge should be restored.
- Confirm how work-managed apps, device enrollment, VPN and security policies
  should be restored with your organization.
- App Store installations may require the same Apple Account and prior
  acquisition. Some installed apps may be iPhone/iPad apps or unavailable in
  the current storefront.

This inventory covers application folders, Homebrew, App Store listings, a
selection of developer tool locations, VS Code extensions, and LaunchAgent
names. It does not prove that every installed app, package, setting, background
service, or piece of data has been found.
