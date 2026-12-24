# Sure

The Portainer stack uses the existing Kubernetes Traefik ingress and stores data
under `/mnt/FranzHopper/appdata/sure`. It does not deploy another proxy.

## Initial setup

Keep `SURE_BIND_ADDRESS=127.0.0.1` during initialization. Generate and retain
the database password, Rails secret, encryption keys, MCP token and administrator
password in a separate secret store; never commit them. The Rails secret and
encryption keys must survive upgrades and restores.

Create the administrator while the service is isolated, then verify the saved
onboarding setting is closed. `ONBOARDING_STATE=closed` applies to a new
database, but an existing setting can override it. Only then change the bind
address to `10.10.10.2` and enable the Traefik and Cloudflare routes.

The published host port is reachable directly from the LAN without Traefik's
SSO and uses HTTP. Sure's own authentication remains necessary. The MCP token
allows financial data to be read and modified; do not expose `/mcp` through a
public route without a separately verified machine-authentication layer. The
Traefik route bypasses its browser SSO middleware only for `/api/`, `/mcp`,
and the public OAuth discovery and exchange endpoints. Sure still authenticates
API and MCP requests with its own token, while OAuth authorization continues
through Sure's browser sign-in flow.

Enable Banking uses `/enable_banking_items/callback`; register the exact callback
URL shown by Sure and complete authorization in the same browser session.

## Backups

The backup service saves database dumps and application storage under the
`backups` volume. Its bundles do **not** contain the Portainer environment
values or this Compose configuration. Keep an independent, recoverable copy of
the encryption keys and other secrets alongside the configuration. The TrueNAS
dataset and its replicas are not encrypted.

The backup service mounts application storage read-only. Do not run its restore
operation against the live stack unchanged: restoring files requires a writable
storage mount. Test a complete restore into an isolated instance before relying
on these backups.
