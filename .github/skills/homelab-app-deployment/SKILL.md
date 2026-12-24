---
name: homelab-app-deployment
description: 'Deploy homelab applications through Kubernetes or Portainer on The Factory, with TrueNAS appdata, existing Traefik authentication and Cloudflare routing. Use when adding, exposing or testing a self-hosted application.'
license: 'Complete terms in LICENSE.txt'
---

# Homelab application deployment

Use the existing repository, Portainer, TrueNAS, Kubernetes Traefik and
Cloudflare conventions. Inspect the live configuration and upstream application
documentation before making changes.

## Placement and storage

- For applications that do not need persistent storage, use Kubernetes and
  the repository's Kustomize and workload-hardening conventions.
- For an application needing persistent storage on The Factory, create its own
  dataset beneath `FranzHopper/appdata`. Use the TrueNAS tool's dry run and
  explicit confirmation requirements; check encryption, snapshots, replication,
  permissions and recovery before storing data. Do not assume snapshots alone
  are an application-consistent backup.
- In the TrueNAS Compose stack, follow `docker/truenas/dawarich.yaml`: define
  named volumes at the bottom and bind them to paths under the appdata dataset.
  Match directory ownership and access to each image's runtime user. Retain
  databases, application files and other required state across redeployments.
- Use a Git-managed Portainer stack and the existing feature-branch/PR workflow.
  Keep secrets out of the repository.

## Secrets and recovery

- Store application credentials in Vaultwarden: use a Login for the
  administrator and a secure note for deployment values such as database
  passwords, API tokens and encryption keys. Reuse an existing item when
  appropriate; do not overwrite or rotate a working key without a plan.
- Preserve long-lived encryption keys and deployment configuration
  independently of application backups. Verify the Vaultwarden recovery copy
  exists before exposing or relying on the application.
- For Kubernetes workloads, use the `vaultwarden-kubernetes-secrets` skill for
  the controller's Login mapping, namespace reflection and verification. Do
  not create competing Secret generators for the same values.

## Routing and verification

- Reuse Kubernetes Traefik; do not deploy another Traefik instance. For a
  service on The Factory, publish its host port for Traefik to reach over the
  LAN and use the existing headless Service and EndpointSlice pattern, such as
  `kubernetes/traefik/ingress/traefik-tracearr.yaml`.
- Apply the existing Traefik authentication middleware for browser access and
  configure the requested hostname in the existing Cloudflare tunnel and DNS.
  Inspect and preserve other tunnel routes; do not replace shared configuration
  blindly. Validate DNS, TLS, routing and unauthenticated denial end to end.
- A published The Factory port is directly reachable on the LAN without
  Traefik authentication, as accepted for this deployment pattern. Do not
  describe that port as SSO-protected; keep the application's own authentication
  enabled and mention any material exposure.
- Protect first-run setup before publishing a service. Confirm the administrator
  exists and signup is closed; do not assume an environment default overrides
  a previously saved application setting.
- Check API, webhook, OAuth callback and MCP authentication separately from the
  browser flow. Avoid broad authentication bypasses; verify the exact client,
  protected route and callback behavior before claiming they work.

## Gotchas

- **Use the existing proxy.** A separate Traefik container is not needed for a
  The Factory app reachable from the Kubernetes ingress.
- **Back up recovery keys separately.** Application backups may omit deployment
  configuration, encryption keys and credentials; test an isolated restore
  before relying on them.
- **A reachable application is not necessarily ready.** Verify its dependencies,
  health and persistent storage as well as browser and machine access.
- **Do not connect financial accounts** without the user's direct consent and
  interactive authorization.

For Portainer operations, also follow the `portainer-mcp-hygiene` skill.
