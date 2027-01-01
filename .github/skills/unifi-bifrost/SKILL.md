---
name: unifi-bifrost
description: 'Read UniFi Network, Protect and InnerSpace through Bifrost Code Mode. Use for UniFi client connectivity, time-bounded camera or network incident evidence, or floor plan and device placement questions.'
---

# UniFi through Bifrost

1. Use `listToolFiles` to check what the active Bifrost key exposes. Read the
   matching `servers/unifi.pyi`, `servers/unifi_protect.pyi` or
   `servers/unifi_innerspace.pyi` stub with `readToolFile`. Use exact names and
   arguments from the stub rather than guessing from the upstream plugin.
2. For a connectivity incident, start with the device identifier and the
   reported time window. Use Network client details and incident evidence.
   If a known camera is relevant, use Protect metadata and incident evidence
   for that camera in the same window. For floor plan questions, query
   InnerSpace status or floor plan metadata. Keep calls and results bounded
   to what the user needs.
3. Distinguish evidence from each source from gaps or inferences. Matching
   timestamps do not prove one event caused the other.

## Gotchas

- Both Bifrost keys expose every tool, including writes and deletes. For an
  investigation, use reads only; change configuration only when the user asks,
  and preview with `confirm=false` first. Report missing data or tools rather
  than switching keys. The direct UniFi endpoint has Network only.
- Do not fetch recordings, camera images or stream URLs for a connectivity
  diagnosis. Report only relevant details from the camera and network results.
- Intelligence provides client skills, not another Bifrost stub. Access,
  Drive and Site Manager are not configured.

See the [UniFi server guide](../../../kubernetes/mcp/README.md#unifi) for
available clients and credential scope.
