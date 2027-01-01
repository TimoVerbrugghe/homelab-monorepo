# External Skills

This folder contains project skills and vendored external skills.

## Project skills

- `unifi-bifrost` for read-only Network, Protect and InnerSpace queries through Bifrost.
- `update-orbitals-recomp-steam-machine` for Orbitals/Liftoff updates and save backups on SteamMachine.
- `update-za-recomp-steam-machine` for safe ZA Recomp updates on SteamMachine.
- `vaultwarden-kubernetes-secrets` for Kubernetes Secret migrations and deployments.

## Managed external skills

- `portainer-mcp-hygiene` from `https://raw.githubusercontent.com/portainer/portainer-mcp/main/skills/portainer-mcp-hygiene/SKILL.md`
- `siderolabs` from `https://docs.siderolabs.com/skill.md`

## Update process

- Automated sync: `.github/workflows/sync-external-skills.yaml` (weekly + manual trigger)
- The sync preserves each skill's local frontmatter and Bifrost routing
  preamble, then refreshes the body from the boundary defined in the workflow.
  Keep local edits above that boundary; review the sync if an upstream boundary moves.
- When changes are detected, the workflow commits and pushes directly to `main`.
