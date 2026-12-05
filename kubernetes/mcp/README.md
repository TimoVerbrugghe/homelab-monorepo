# Hosted MCP servers

For the complete personal Cloud registration list and outstanding steps, see
[Copilot Cloud MCP setup](copilot-cloud-setup.md).

The `mcp` Kustomization installs UniFi Network, Proxmox, Kubernetes, TrueNAS and
Talos MCP servers. Traefik exposes only `/mcp`; Cloudflare Tunnel routes the
public hosts to Traefik. Kubernetes and TrueNAS use Supergateway to require a
separate bearer token before forwarding requests.

## Provision credentials

Create separate Vaultwarden Logins using the
[Vaultwarden mapping](../utilities/bitwarden/vaultwarden-secrets/README.md).
Sync the Secrets into `shared-credentials` and reflect each only into `mcp`.

| Secret | Keys | Value source |
| --- | --- | --- |
| `unifi-mcp-controller` | `username`, `password` | Dedicated local UniFi account; the server verifies the controller's publicly trusted certificate |
| `unifi-mcp-ingress` | `token` | Fresh random bearer token (at least 32 printable characters) |
| `proxmox-mcp-backend` | `username`, `token-name`, `token` | Dedicated Proxmox identity and privilege-separated API token with `PVEAuditor` on the intended inventory scope |
| `proxmox-mcp-ingress` | `token` | Fresh random bearer token, distinct from both the Proxmox API token and the UniFi bearer token |
| `kubernetes-mcp-ingress` | `token` | Fresh random bearer token for the Kubernetes gateway |
| `truenas-mcp-ingress` | `token` | Fresh random bearer token for the TrueNAS gateway |
| `truenas-mcp-backend` | `username`, `token` | Dedicated TrueNAS user and API key |
| `talos-mcp-ingress` | `token` | Fresh random bearer token; Vaultwarden Login with password mapped to `token` |
| `talosconfig-secret` | `talosconfig` | Reflect the existing Secret from `upgrade-notification`; do not create a competing Vaultwarden owner |

The Kubernetes, TrueNAS and Talos ingress tokens are stored in Vaultwarden and
reflected into `mcp`. The Proxmox and TrueNAS backend Secrets were provisioned
manually for initial testing and contain placeholders. The ingress tokens have
protected recovery copies in the session artifact. Migrate the manual backend
Secrets to Vaultwarden using a staged
cutover: pause sync, retain recovery copies, and create the Logins with the
desired values. Resume sync and verify the source values and ownership in
`shared-credentials`. Replace the conflicting manual Secrets in `mcp` only
after recovery is verified, then verify the new mirrors' values and Reflector
ownership before restarting the Deployments. Use real backend credentials in
the Logins; do not delete manual Secrets without verified recovery.

All deployments require their Secrets at startup. UniFi disables mutations
via its tool policy, and Proxmox exposes only inventory tools. Enforce these
permissions on the backend identities too. After rotating a Secret, restart
the corresponding Deployment; environment variables are not updated in
running containers.

## Add to Copilot Cloud

Use **Add > MCP server** in [Copilot Customize](https://github.com/copilot/customize)
with Streamable HTTP. Create the gateway tokens in
[Personal MCP server secrets](https://github.com/settings/copilot/agent-secrets)
and reference them in the `Authorization` header:

| Server name | URL | Header value |
| --- | --- | --- |
| `homelab-unifi` | `https://unifi-mcp.timo.be/mcp` | `Bearer $COPILOT_MCP_UNIFI_HTTP_TOKEN` |
| `homelab-proxmox` | `https://proxmox-mcp.timo.be/mcp` | `Bearer $COPILOT_MCP_PROXMOX_HTTP_TOKEN` |
| `homelab-kubernetes` | `https://kubernetes-mcp.timo.be/mcp` | `Bearer $COPILOT_MCP_KUBERNETES_TOKEN` |
| `homelab-truenas` | `https://truenas-mcp.timo.be/mcp` | `Bearer $COPILOT_MCP_TRUENAS_HTTP_TOKEN` |
| `homelab-talos` | `https://talos-mcp.timo.be/mcp` | `Bearer $COPILOT_MCP_TALOS_HTTP_TOKEN` |

If public DNS or the Cloudflare tunnel does not already route these hosts to
Traefik, configure that route before adding either server. From outside the
LAN, verify that an unauthenticated MCP `initialize` returns `401`, then
initialize with the bearer token and call an inventory tool. Do not copy
backend credentials into Copilot or migrate the old Actions configuration
until the new route works.

For Home Assistant, use the existing **ha-mcp custom-component webhook**, not
the native Home Assistant MCP endpoint. Copy the webhook path from
`.github/mcp.json` and replace its Tailscale origin with
`https://hass.timo.be`; keep the existing bearer-token header. Confirm an
authenticated MCP initialization works through that public address before
switching. Treat the webhook path as sensitive.

Portainer can instead use a personal **Local** server: command `uvx`,
arguments `--from mcp-portainer~=2.45.0 mcp-portainer`, and environment
variables `PORTAINER_URL=https://portainer.timo.be` and
`PORTAINER_API_KEY=$COPILOT_MCP_PORTAINER_TOKEN`. This runs inside the cloud
sandbox, not on the laptop, and requires `uvx`, package access, and a
reachable Portainer API there; verify those prerequisites in a cloud session.
The MCP server's minor version should match the Portainer instance.

Kubernetes MCP uses a dedicated `kubernetes-mcp-caller` ServiceAccount bound
to `cluster-admin`, as requested. The gateway accepts a separate bearer
credential and forwards the caller's Kubernetes token to the private MCP
server. This grants full cluster read and write access to anyone holding the
gateway token, including every personal Cloud session that can use it. The
caller token is a long-lived Kubernetes-generated Secret: rotate it and restart
the Deployment when needed. To revoke cluster access immediately, remove the
`kubernetes-mcp-caller-cluster-admin` ClusterRoleBinding. Revoke a compromised
gateway token by replacing the Secret and restarting the Deployment; update the
personal MCP secret too.

The TrueNAS bridge downloads the upstream Linux amd64 release at startup and
checks its pinned SHA-256 digest. It verifies TLS for
`truenas.local.timo.be`; the current backend Secret contains placeholders, so
readiness only proves the gateway is listening, not that TrueNAS is usable.

## Talos configuration and policy

Talos uses the official `ghcr.io/siderolabs/siderolabs-mcp-server:v0.2.0`
image with native authenticated Streamable HTTP, not Supergateway or Omni.
Cloudflare routes `talos-mcp.timo.be` to Traefik with TLS origin name
`talos-mcp.kubernetes.timo.be`.

`upgrade-notification/talosconfig-secret` remains owned by its original
Kustomize generator. Its generator annotations allow Reflector to copy it only
into `mcp`. The existing upgrade-notification CronJob is unchanged.
Do not generate a second Secret or copy this bootstrap credential into
Vaultwarden. For routine deployment use `kubectl apply -k kubernetes/mcp`;
do not reapply the credential-bearing source directory without its correct
local `talosconfig` input.

Init containers copy the reflected file into a private memory-backed volume,
then configure the three control-plane endpoints on that copy. They do not
modify the source. The MCP uses context `sectorfive`; callers supply `nodes`
and omit `cluster`. TCP probes check only the listener because upstream has
no health endpoint. Public version and service calls were verified separately.

The reused certificate grants `os:admin` and expires April 9, 2027.
`talos-configmap.yaml` adds a narrower server policy: version, logs, dmesg,
selected operational resources and read-only image factory tools. Unmatched
calls are denied, including machine configuration, secrets and schematic
creation. This policy is deliberately read-oriented; changing it broadens
what every holder of the HTTP token can do. It is not a replacement for
Talos certificate RBAC.

Rotate the talosconfig through its existing source workflow, verify the
reflected copy and restart `deployment/talos-mcp`: init-time copies do not
refresh in running pods. Restart after policy changes too. Rotate the gateway
token in Vaultwarden, verify its `shared-credentials` source and `mcp` mirror,
restart the Deployment and update the personal Copilot secret. To stop public
access immediately, scale `deployment/talos-mcp` to zero.
