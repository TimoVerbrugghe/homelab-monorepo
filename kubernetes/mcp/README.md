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
Proxmox needs a dedicated identity and privilege-separated token with
`PVEAuditor` on the intended inventory scope. Enforce read-only access on
these backend identities as well as in the MCP tool policies.

When migrating a manually provisioned Secret, pause Vaultwarden sync, retain a
recovery copy and configure its Login. Resume sync and verify source values and
ownership in `shared-credentials`. Only then replace the conflicting manual
Secret in `mcp`; verify the mirror's values and Reflector ownership before
restarting the Deployment. Never delete a manual Secret without verified
recovery.

After rotating a Secret, restart the corresponding Deployment: environment
variables do not update in running containers. TrueNAS gateway readiness only
checks the listener, not whether its backend credentials work.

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
the OAuth client's scopes. API-backed tools do not require joining the
tailnet; tools that depend on the local Tailscale CLI or daemon may not work
in this deployment. Network lock management is a placeholder in version 1.3.4.

## Talos configuration and policy

Reflect the existing `upgrade-notification/talosconfig-secret` into `mcp`;
do not create a competing Secret or copy this bootstrap credential into
Vaultwarden. Do not reapply the credential-bearing source directory without
its correct local `talosconfig` input.

The reused certificate grants `os:admin` and expires April 9, 2027.
`talos-configmap.yaml` restricts the server to a read-oriented allowlist, but
is not a replacement for Talos certificate RBAC.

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
