# Hosted MCP servers

For client configuration and the server list, see
[Homelab MCP servers](../../mcp/README.md).

## Provision credentials

Create workload credentials as separate Logins using the
[Vaultwarden mapping](../utilities/bitwarden/vaultwarden-secrets/README.md):
sync them to `shared-credentials` and reflect them only into `mcp`. Bootstrap
and Kubernetes-generated Secrets retain their existing owners. Use distinct
random bearer tokens of at least 32 printable characters for ingress, separate
from backend credentials. UniFi needs a dedicated local controller account;
Proxmox needs a dedicated identity and privilege-separated token.

The MCP servers block no tools, so each backend identity decides what actually
works. A read-only one (such as a `PVEAuditor` token or a view-only UniFi or
TrueNAS account) makes write calls fail with a permission error; grant it the
role you want the gateway to have.

When migrating a manually provisioned Secret, pause Vaultwarden sync, retain a
recovery copy and configure its Login. Resume sync and verify source values and
ownership in `shared-credentials`. Only then replace the conflicting manual
Secret in `mcp`; verify the mirror's values and Reflector ownership before
restarting the Deployment. Never delete a manual Secret without verified
recovery.

After rotating a Secret, restart the corresponding Deployment: environment
variables do not update in running containers. TrueNAS gateway readiness only
checks the listener, not whether its backend credentials work. Supergateway
reclaims idle TrueNAS MCP sessions and their child processes after five minutes
(`--sessionTimeout 300000`). This is not a deadline for active requests.

## Container image updates

The MCP Deployments follow upstream rolling image tags. Keel polls every 24
hours and rolls the workload when a digest changes on the configured tag.
Init-container tracking includes the Bifrost sidecars and the Talos and TrueNAS
setup containers. The two Litestream containers follow the same channel.

Portainer MCP uses `:2.45`, the upstream rolling patch channel for that
Portainer minor. Upstream does not publish `:latest`; select the matching
rolling channel when the Portainer minor changes. The TrueNAS MCP server
itself is a downloaded release binary, not a container image; its version and
SHA-256 check are unchanged by Keel.

VersityGW in the Portainer backup stack uses its rolling `:latest` tag. The
stack opts in to Watchtower; Watchtower must be running on the same Docker
engine on The Factory.

## Bifrost gateway

Bifrost exposes the in-cluster servers and selected HTTPS upstreams as one endpoint,
`https://bifrost-mcp.timo.be/mcp`, in
[Code Mode](https://docs.getbifrost.ai/mcp/code-mode). The
[dashboard](https://bifrost.timo.be/workspace/mcp-registry) uses a separate
Cloudflare hostname behind Traefik forward auth and Bifrost's admin login.
The MCP endpoint still uses Bifrost bearer keys, not browser sign-in.

Set `client.allowed_origins` to `https://bifrost.timo.be` so Bifrost recognizes
browser requests from the dashboard's public HTTPS origin without a wildcard.
This CORS setting does not change dashboard sign-in or MCP authentication.

Bifrost serves its public OAuth client metadata at
`GET https://bifrost.timo.be/api/oauth/client-metadata.json`. Traefik exempts
only this GET from dashboard forward auth so OAuth providers such as
Cloudflare can fetch it without a browser session. The OAuth callback and
other dashboard endpoints still require dashboard sign-in.

Configuration lives in `bifrost-config.json`. Bifrost needs a config store to
run MCP. SQLite still runs on local `emptyDir` storage, but Litestream now
restores its config database from TrueNAS before Bifrost starts and replicates
updates asynchronously. `bifrost-config.json` remains authoritative for
declared settings; don't rely on dashboard edits to override it.

### Bifrost prerequisites

1. Create a Login named `bifrost-secrets` in Vaultwarden's
   `kubernetes-secrets` folder. Its password is the virtual key: `sk-bf-`
   followed by at least 32 random characters. Add a hidden field
   `admin-password`, set `secret-key-password=virtual-key`,
   `namespaces=shared-credentials`, `context-name=sectorfive`, and the four
   Reflector annotations shown under Tailscale below.
2. Create separate `themarr-mcp-auth` and `subgen-mcp-auth` Logins in
   `kubernetes-secrets`. Put the Themarr API key in the first Login's password
   with `secret-key-password=API_KEY`; put the Subgen agent API key in the
   second Login's password with `secret-key-password=AGENT_API_KEY`. Add no
   other secret fields. For both Logins, set `namespaces=shared-credentials`,
   `context-name=sectorfive`, and the four annotations shown under Tailscale
   below, using `mediaplayback,mcp` for both
   `reflector.v1.k8s.emberstack.com/reflection-allowed-namespaces` and
   `reflector.v1.k8s.emberstack.com/reflection-auto-namespaces`. Each resulting
   Secret should contain only its one intended key.
3. Before changing consumers, verify each source in `shared-credentials` and
   its mirrors in both destination namespaces are controller-owned and contain
   exactly the intended key. Compare the values privately; do not print or
   copy them into Git, chat, shell history, or logs. Then roll out the `mcp`
   and `mediaplayback` resources so Bifrost, Themarr, and Subgen use the new
   Secrets. Keep the remaining Themarr and Subgen application keys on
   `themarr-secrets` and `subgen-secrets`, respectively.
4. Only after the new references are deployed and verified, remove `mcp` from
   the allowed and automatic reflection namespaces on the old
   `themarr-secrets` and `subgen-secrets` Logins and their source Secrets.
   Remove the duplicate `API_KEY` and `AGENT_API_KEY` entries from those old
   Login items after confirming no remaining consumer needs them. Retain the
   original Logins, their other application keys, and `mediaplayback`
   reflection. This cleanup is a separate post-deployment operation.
5. Add `bifrost-mcp.timo.be` and `bifrost.timo.be` to the Kubernetes
   Cloudflare tunnel, pointing both at Traefik's HTTPS origin.
6. Create a separate Login named
   `bifrost-operator-secrets` with `secret-key-password=virtual-key` and the
   same namespace, context and Reflector fields as `bifrost-secrets`. Use a
   different random `sk-bf-` key and add these hidden fields:

   | Field | Value |
   | --- | --- |
   | `dawarich-token` | Dawarich bearer token, without the `Bearer` prefix |
   | `home-assistant-url` | Full Home Assistant HTTPS MCP webhook URL |
   | `home-assistant-token` | Home Assistant bearer token, without the `Bearer` prefix |
   | `portainer-api-key` | Portainer API key; scope the identity to the intended environments |
   | `portainer-gate-token` | A distinct random token of at least 32 characters for the loopback sidecar |
   | `web-iq-api-key` | Microsoft Web IQ API key, sent as `x-apikey`; usage counts against its quota |

7. Create a separate `sure-bifrost-secrets` Login in `kubernetes-secrets`
   with the existing Sure MCP bearer token as its password,
   `secret-key-password=api-token`, and the same namespace, context and
   Reflector fields as `bifrost-secrets`. Do not reflect the entire Sure
   deployment credential set.
8. Provision the [Bifrost backup store](#bifrost-backup-store).
9. After the Secrets have synced, deploy both the `mcp` and `mediaplayback`
   resources.

Kustomize rolls Bifrost when `bifrost-config.json` changes. Restart
`deployment/bifrost` after rotating any of the Secrets.

### Google Workspace OAuth

The official Gmail, Drive and Calendar MCP servers are declared in Git,
with shared OAuth sign-in and Google's documented read and write scopes.
Bifrost allows all tools the servers expose to both keys. Every key holder
acts as the Google account that authorized the server. Google can
still restrict writes by file, account policy, or required MCP approval
prompts; not all clients can present those prompts.

1. Follow [Google's Workspace MCP setup guide](https://developers.google.com/workspace/guides/configure-mcp-servers).
   Enable all three MCP servers and configure consent for the scopes listed
   under each Google client's `oauth_config` in
   [`bifrost-config.json`](bifrost-config.json). Create a **Web application**
   OAuth client marked for use by an AI-powered agent. Register the exact
   redirect URI `https://bifrost.timo.be/api/oauth/callback`.
2. In Vaultwarden's `kubernetes-secrets` folder create
   `bifrost-google-oauth-secrets`. Use the OAuth client secret as the
   password with `secret-key-password=client-secret`, add a hidden
   `client-id` field, and use the same namespace, context and `mcp`
   Reflector settings as `bifrost-secrets`.
3. Once the Secret is mirrored into `mcp`, restart `deployment/bifrost`.
   In the MCP Server Catalog, verify each Google server and complete
   consent in the browser. If a server was already authorized with read-only
   scopes, reauthorize it for write access. Until then the other MCP servers
   work without the Google Secret.

Bifrost requests offline access for refresh tokens. Google consent settings
and account policy can still require reauthorization. Treat the TrueNAS
SQLite backups as credential-bearing once a Google account is connected.

### Microsoft personal OAuth

The `microsoft_personal` upstream runs
[Softeria's Microsoft 365 MCP server](https://github.com/Softeria/ms-365-mcp-server)
on pod loopback. Bifrost signs in directly to Microsoft's `consumers`
authority and passes the delegated Graph access token to the sidecar. The
sidecar has no ingress and does not store account credentials.

Both keys can use the enabled Outlook mail and calendar, OneDrive, OneNote,
To Do, Contacts, and personal profile tools. This includes writes and OneDrive
file search. Excel workbook APIs, Planner, Microsoft Search, and
work/school-only endpoints are not enabled.

1. In Microsoft Entra, register an app that accepts **personal Microsoft
   accounts**. Add `https://bifrost.timo.be/api/oauth/callback` as a **Web**
   redirect URI. Add the Microsoft Graph **delegated** permissions listed in
   the `microsoft_personal` entry in [`bifrost-config.json`](bifrost-config.json).
   `offline_access` is the OAuth scope for refresh tokens; it is not an
   application permission. Create a client secret and copy its **Value**.
2. Create a Login named `bifrost-microsoft-oauth-secrets` in Vaultwarden's
   `kubernetes-secrets` folder. Put the client secret value in **Password**,
   set `secret-key-password=client-secret`, and store the Application (client)
   ID in a hidden `client-id` field. Use the same namespace, context, and
   `mcp` Reflector settings as for `bifrost-secrets`.
3. Verify both Secret keys have synced to `mcp`, then restart
   `deployment/bifrost`. In the
   [MCP Server Catalog](https://bifrost.timo.be/workspace/mcp-registry),
   authorize `microsoft_personal` with your personal account. Verify a
   read-only call before using write tools.

The OAuth credentials are optional at startup; other upstreams still work
before Microsoft setup. Every key holder acts as the authorized Microsoft
account. After sign-in, protect the SQLite backups as
credential-bearing data.

### Tailscale Docs OAuth

`tailscale_docs` uses [Kapa's public MCP server](https://docs.kapa.ai/retrieval/hosted-mcp-server),
separate from the in-cluster `tailscale` server that manages the tailnet.
In the [MCP Server Catalog](https://bifrost.timo.be/workspace/mcp-registry),
open `tailscale_docs`, click **Authorize**, and sign in with Google or GitHub.
Bifrost discovers the OAuth endpoints and registers itself; no Vaultwarden
Login is needed. Both gateway keys can search and fetch public docs using
the shared authorization, subject to Kapa's rate limits.

### Media, Nextcloud, Cloudflare and docs servers

These servers follow upstream `latest` tags, which Keel polls daily, so an
upstream release can add tools or change behaviour without review. They have no
IngressRoute; only Bifrost calls them.

| Deployment | Upstream | How Bifrost authenticates |
| --- | --- | --- |
| `arr-mcp` | [mcp-arr](https://github.com/aplaceforallmystuff/mcp-arr) behind supergateway | Bearer token |
| `seerr-mcp` | [overseerr-mcp](https://github.com/jhomen368/overseerr-mcp) behind supergateway | Bearer token |
| `plex-mcp` | [plex-mcp-server](https://github.com/niavasha/plex-mcp-server) behind supergateway | Bearer token |
| `jellyfin-mcp` | [jellyfin-mcp](https://github.com/jaredtrent/jellyfin-mcp) | Bearer token |
| `qbittorrent-mcp` | [qbittorrent-mcp-rs](https://github.com/nicholaswilde/qbittorrent-mcp-rs), legacy SSE | Bearer token |
| `nextcloud-mcp` | [nextcloud-mcp-server](https://github.com/cbcoutinho/nextcloud-mcp-server), pass-through mode | Your Nextcloud app password |
| `nixos-mcp` sidecar in Bifrost | [mcp-nixos](https://github.com/utensils/mcp-nixos) | Pod loopback only |

Provision the credentials as Logins in `kubernetes-secrets`, one key per
Secret, with `namespaces=shared-credentials`, `context-name=sectorfive` and the
four Reflector annotations shown under Tailscale below.

| Login | `secret-key-password` | Password |
| --- | --- | --- |
| `arr-mcp-ingress`, `seerr-mcp-ingress`, `plex-mcp-ingress`, `jellyfin-mcp-ingress`, `qbittorrent-mcp-ingress` | `token` | A distinct random token of at least 32 characters |
| `prowlarr-api-key` | `api-key` | Prowlarr API key |
| `seerr-api-key` | `api-key` | Seerr API key |
| `jellyfin-mcp-api-key` | `api-key` | A Jellyfin API key for this server only |
| `nextcloud-mcp-auth` | `authorization` | `Basic`, a space, then base64 of `username:app-password` |

Also add `mcp` to the two namespace annotations of the existing
`sonarr-api-key`, `radarr-api-key`, `plex-token` and
`keel-qbittorrent-credential` Logins. Annotation-only edits don't sync, so
apply the same values to each Secret in `shared-credentials` with
`kubectl annotate --overwrite`.

A Jellyfin API key has full administrator rights. The Nextcloud app password
(**Personal settings > Security**) grants access to everything that user can
reach. Bifrost starts without these Secrets; the affected server stays
unavailable until they exist. Restart `deployment/bifrost` after creating them.

For `cloudflare`, open the
[MCP Server Catalog](https://bifrost.timo.be/workspace/mcp-registry), click
**Authorize** and choose the permissions on Cloudflare's consent screen. Both
gateway keys get whatever you grant there, including write access.
`cloudflare_docs`, `microsoft_docs`,
`deepwiki` and `context7` are public and need no credential. Queries sent to
them leave the homelab, so don't include private details. DeepWiki and Context7
return third-party content that can contain prompt injection.

For `paypal`, click **Authorize** in the same catalog and sign in to PayPal.
Both gateway keys then act on that account, including invoices, payments,
refunds and disputes, so review those tool calls before approving them.

### Gatus, Traefik, AdGuard Home, Bazarr and Tracearr

Only Bifrost calls these servers; each requires its own bearer token, because
the cluster's Flannel network does not enforce NetworkPolicies.

| Deployment | Upstream | Access |
| --- | --- | --- |
| `gatus-mcp` | [gatus-mcp](https://github.com/adambenhassen/gatus-mcp) behind an nginx token proxy | Reads status and history |
| `traefik-mcp` | [traefik-mcp-go](https://github.com/virtualben89/traefik-mcp-go) | Read-only |
| `adguardhome-mcp` | [mcp-adguard-home](https://github.com/Samik081/mcp-adguard-home) behind supergateway | Read-only tier |
| `mediastack-mcp` | [arr-mcp](https://github.com/bardesss/arr-mcp) | Bazarr read and write; Jellyfin and Tracearr read-only |

Gatus, Traefik and AdGuard Home are configured through their ConfigMaps or
manifests, so change them in Git. Gatus lists `submit_external_result`, which
fails because no external endpoint or `GATUS_TOKEN` is configured. AdGuard
Home query logs and statistics come from `adguardhome-0` only.
Traefik MCP uses stateless Streamable HTTP with JSON responses for Bifrost
compatibility; bearer authentication is still required.

`mediastack-mcp` is separate from `arr-mcp`, which still serves Sonarr, Radarr
and Prowlarr. Its init container writes `config.yaml` at every start with a
random, unusable password hash, so the web UI stays locked. Jellyfin is
configured because Tracearr's transcode report needs a media server; Jellyfin
write tools are listed but refused.

Create these Logins in `kubernetes-secrets`, with `namespaces=shared-credentials`,
`context-name=sectorfive` and the four Reflector annotations for `mcp`:

| Login | `secret-key-password` | Password |
| --- | --- | --- |
| `gatus-mcp-ingress`, `traefik-mcp-ingress`, `adguardhome-mcp-ingress`, `mediastack-mcp-ingress` | `token` | A distinct random token of at least 32 characters |
| `tracearr-api-key` | `api-key` | Tracearr API key (**Settings > Data & API > API**, signed in as owner) |

Also add `mcp` to the namespace annotations of `adguardhome-password` and
`bazarr-api-key`, and apply the same values to their Secrets in
`shared-credentials`. Without `tracearr-api-key`, `mediastack-mcp` starts without
Tracearr; restart it after creating the Login.

### Bifrost backup store

Deploy [`bifrost-backups.yaml`](../../docker/truenas/bifrost-backups.yaml)
through Portainer on The Factory, with no public ingress. The stack uses
`FranzHopper/appdata/bifrost-backups`, an unencrypted application dataset.
Keep it in the local Appdata snapshot and replication tasks. Before adding
credentials or data, exclude this dataset from offsite Appdata replication:
SQLite backups can contain OAuth tokens, and S3 TLS does not encrypt data
at rest.

- Provision `data/{objects,iam}` and `private` under the dataset,
  accessible to UID/GID `1000:1000`. Put the TLS certificate (IP SAN
  `10.10.10.2`), private key and
  [root credential file](../../docker/truenas/bifrost-backups.env.template)
  at `private/tls.crt`, `private/tls.key` and `private/root.env`. Restrict access
  to the private directory and never put these credentials in Git.
- Create the root-owned, private `bifrost-backups` bucket and a dedicated
  non-admin S3 identity allowed to list the bucket and read, write and delete
  objects under `config/`. Litestream needs delete access to prune its history.
  Keep the root S3 credentials off Kubernetes. Retain backup history with
  ZFS snapshots of the dataset independent of Litestream's own retention.
- Create a Vaultwarden Login named `bifrost-backup-secrets` in
  `kubernetes-secrets` with `secret-key-password=secret-access-key`, a hidden
  `access-key-id` field, and the same namespace, context and Reflector
  fields as `bifrost-secrets`. In `mcp`, create the `bifrost-backup-ca`
  ConfigMap with the CA certificate as `ca.crt`. The init container and
  sidecar verify the TrueNAS endpoint over HTTPS using that CA.

When switching from an unreplicated pod, preserve any state not declared
in Git with a consistent SQLite backup before replacing the pod. Copying
the live `config.db` file alone can miss committed WAL transactions.

The restore init container only skips a confirmed empty replica. An
unreachable bucket, bad credentials or an invalid restore blocks a new pod
instead of starting Bifrost with an empty database. An already-running pod can
keep serving during a TrueNAS outage, but writes not yet replicated can be
lost if that pod is replaced. This is backup and restore, not HA: use one
replica with `Recreate` and replace the pod via a Deployment rollout, not by
deleting the pod directly. `kubectl -n mcp logs deploy/bifrost -c
restore-config-db` shows the restore result; use `-c litestream` to check
replication separately from gateway health.

### Upstream connections

Bifrost connects to in-cluster MCP servers directly without going through
Traefik. Their authentication still applies because NetworkPolicies are not
enforced here.

- Every upstream sets `needs_session_stickiness` so Bifrost reuses one MCP
  session instead of opening one per call. TrueNAS calls still take about a
  second longer through Bifrost than directly; the cause is not yet known.
- Proxmox and UniFi allow the Service DNS name in their `Host` allowlists.
- The `socat` sidecar forwards `127.0.0.1:3001` to the Tailscale MCP Service,
  keeping the upstream's default localhost `Host` validation enabled.
- qbittorrent-mcp-rs reads its connection settings from variables with a
  doubled prefix, such as `QBITTORRENT_QBITTORRENT_HOST`.
- Talos is capped at MCP protocol `2025-11-25` for Bifrost tool discovery.
- Dawarich and Home Assistant use their authenticated HTTPS endpoints. The Home
  Assistant webhook URL is stored as a secret, not in the ConfigMap.
- Portainer MCP runs as a loopback-only sidecar and calls Portainer over
  certificate-verified HTTPS. Bifrost sends the sidecar gate token and the
  Portainer API key. Raw Docker and Kubernetes proxy tools are enabled.
- Sure uses its authenticated HTTPS endpoint and the static token configured
  with `MCP_API_TOKEN` and `MCP_USER_EMAIL`. The existing direct OAuth
  connection is unchanged. Both gateway keys use the same upstream token.
- Web IQ, Shelly Docs and SideroLabs Docs use their public HTTPS MCP endpoints.
  Tailscale Docs uses its public HTTPS MCP endpoint with
  [shared OAuth](#tailscale-docs-oauth).

### Tool access

The `copilot` and `homelab-operator` keys can both call every tool that each
connected server offers. That includes writes and deletes, pod exec and run,
the raw Docker and Kubernetes proxies, secret reads, Talos reboots and
upgrades, Proxmox command execution, UniFi changes, and your Home Assistant,
Google and Microsoft accounts.

The servers add no restrictions of their own: Proxmox has no tool allowlist and
runs commands in `audit_only` mode, the Talos policy allows every tool, UniFi
has no read-only mode or policy gates, and Tailscale runs at the `admin` risk
level. Backend account permissions still apply.

Treat both keys like your own administrator credentials. The endpoint is
public, so anyone who has a key can change or destroy live state. Code Mode
exposes only four meta-tools, so a client cannot prompt for approval per
upstream tool. Tools added by an upstream upgrade are available immediately to
both keys.

A Code Mode script, including all its tool calls, is limited to 300 seconds.

## UniFi

The [upstream suite](https://github.com/sirkirby/unifi-mcp#servers) ships
separate servers for each UniFi application. The original `unifi` client and
its direct HTTPS endpoint still serve **Network** only.

| Bifrost client | Server |
| --- | --- |
| `unifi` | Network: clients, devices, configuration and incidents |
| `unifi_innerspace` | InnerSpace: floor plans, walls and device placement |
| `unifi_protect` | Protect: cameras, detections and recordings |

Protect and InnerSpace have ClusterIP Services only. Bifrost uses the same
`unifi-mcp-ingress` bearer for all three internal connections; no credentials
are copied to new namespaces. The pods use the existing `unifi-mcp-controller`
login over verified TLS. Its permissions on each installed app decide what can
be read or changed. Changes use upstream's default preview-and-confirm mode.

After rotating the shared bearer, restart Bifrost and all three UniFi
Deployments. After rotating the controller login, restart just the UniFi
Deployments. TCP probes only check the listeners. After rollout, verify tool
discovery and a read through Bifrost for each client with the intended key.

Access and Drive are intentionally excluded. Site Manager is not enabled:
it needs a separate [Site Manager-only API key](https://github.com/sirkirby/unifi-mcp/tree/main/apps/sitemanager#configure)
for `api.ui.com`, not a local controller login. Keep that key in its own
Vaultwarden Login reflected only to `mcp` before adding the server. It can
read every console the issuing account can see.

Intelligence is a client-side skills bundle, not an MCP server. The
[UniFi Bifrost skill](../../.github/skills/unifi-bifrost/SKILL.md) covers
read-only investigations across Network and Protect without the vendor relay.

## Network isolation

The cluster's current Flannel setup does not enforce NetworkPolicies. The MCP
policies describe intended restrictions, but other pods can reach gateway
listeners and must still authenticate. The Kubernetes MCP backend binds to
loopback so that only containers in its own pod can reach it.

## Kubernetes access

The Kubernetes MCP caller has `cluster-admin`: anyone with its gateway token
has full cluster read and write access. To revoke cluster access immediately,
remove the `kubernetes-mcp-caller-cluster-admin` ClusterRoleBinding. Revoke a
compromised gateway token by rotating its Secret, restarting the Deployment
and updating the personal MCP secret. The caller's Kubernetes-generated token
is long-lived; rotate it and restart the Deployment when needed.

## Tailscale credentials and policy

Create a Login named `tailscale-mcp-backend` in Vaultwarden's
`kubernetes-secrets` folder. Put the OAuth client secret in its password,
add a hidden custom field `client-id` for the OAuth client ID, and add these
text fields:

| Field | Value |
| --- | --- |
| `secret-key-password` | `client-secret` |
| `namespaces` | `shared-credentials` |
| `context-name` | `sectorfive` |
| `secret-annotation` | `reflector.v1.k8s.emberstack.com/reflection-allowed=true` |
| `secret-annotation` | `reflector.v1.k8s.emberstack.com/reflection-allowed-namespaces=mcp` |
| `secret-annotation` | `reflector.v1.k8s.emberstack.com/reflection-auto-enabled=true` |
| `secret-annotation` | `reflector.v1.k8s.emberstack.com/reflection-auto-namespaces=mcp` |

Use the password of the separate `tailscale-mcp-ingress` Login as the client
bearer token. After both Secrets have synced and their mirrors are verified,
restart `deployment/tailscale-mcp` if it is already running.

The server permits read, write and admin tools, including destructive
operations. Anyone with the bearer token can invoke the operations allowed by
the OAuth client's scopes.

### Tailscale node for CLI tools

API-backed tools work without joining the tailnet. `get_network_status`,
`list_local_peers`, `ping_peer`, `connect_network`, `disconnect_network`,
setting an exit node and the local parts of the diagnostics need the Tailscale
CLI. The server image has none, so an init container copies it in and a
userspace `tailscaled` sidecar provides the node. These tools act on that
`tailscale-mcp` node, not on your other devices; `disconnect_network` takes it
off the tailnet until the pod restarts.

1. In the tailnet policy file, add `tag:mcp` to `tagOwners`. Grant it access to
   the devices it should see and ping, unless your policy already allows that.
2. Create a separate OAuth client with the **Auth Keys** write scope and
   `tag:mcp`. Its secret does not expire, unlike an auth key.
3. Create a Login named `tailscale-mcp-node` with
   `secret-key-password=authkey`. Set the password to
   `<client secret>?ephemeral=true&preauthorized=true`. Use the same namespace,
   context and Reflector fields as above.
4. Restart `deployment/tailscale-mcp`.

Without the Login the sidecar waits for an interactive sign-in and only the CLI
tools fail.

## Talos configuration and policy

Reflect the existing `upgrade-notification/talosconfig-secret` into `mcp`;
do not create a competing Secret or copy this bootstrap credential into
Vaultwarden. Do not reapply the credential-bearing source directory without
its correct local `talosconfig` input.

The reused certificate grants `os:admin` and expires April 9, 2027.
`talos-configmap.yaml` allows every tool, including reboot, upgrade, rollback
and applying machine configuration; only the certificate's role limits it.
The policy is read at startup, so bump `homelab.io/policy-revision` in
`talos-deployment.yaml` when changing it.

The GitHub credential rotation workflow updates GitHub secrets only; it does
not update this Kubernetes Secret. When rotating, securely obtain a valid
renewed talosconfig and replace the protected, untracked
`kubernetes/talos/upgrade-notification/talosconfig` generator input. Verify the
input before applying `kubectl apply -k kubernetes/talos/upgrade-notification/`.
Confirm that the source Secret contains the renewed value and that the `mcp`
mirror reflects it before restarting `deployment/talos-mcp`: its init-time
copy does not refresh in running pods. Keep a protected recovery copy of the
previous input.

Restart after policy changes too. For the ingress token, verify the Vaultwarden
source and mirror before restarting the Deployment and updating the personal
Copilot secret. To stop public access immediately, scale
`deployment/talos-mcp` to zero.
