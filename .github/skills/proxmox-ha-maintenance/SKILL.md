---
name: proxmox-ha-maintenance
description: 'Temporarily disarm and re-arm Proxmox HA fencing for Ethernet cable swaps or network maintenance. Use when asked to pause HA, prevent watchdog reboots during cable changes, or restore HA protection afterward.'
---

# Proxmox HA network maintenance

Pause HA fencing for planned network interruptions without stopping or migrating
running guests, then restore protection when connectivity is stable.

## When to use

- The user asks to disarm HA before swapping an Ethernet cable or maintaining a switch.
- The user asks to re-arm HA after maintenance or check whether fencing is paused.
- The user wants cable-swap commands without executing them.

## Scope and access

This procedure affects the **entire Lyoko cluster**, not just the node whose cable
is being changed. Disarming pauses automatic fencing, failover, and recovery.
Guests retain their current running/stopped state.

Use an explicit user request for the intended action. An explanation, request to
create this skill, or status check does not authorize changing live HA state.
Explain the cluster-wide impact before executing a requested disarm.

Read the `proxmox` group in [the inventory](../../../ansible/inventory/hosts.yaml)
for the current hosts and SSH users. The cluster currently contains
`forestsector`, `icesector`, and `mountainsector`, with SSH user `root`.
Use any reachable member; the command need not run on the current HA master.

On this Mac, the existing authorized identity is `~/.ssh/proxmox_ed25519`.
Use it if available; elsewhere use an existing authorized identity. Never read,
copy, commit, or request private-key contents, and do not bypass host-key checks.

```bash
ssh -i ~/.ssh/proxmox_ed25519 -o IdentitiesOnly=yes -o BatchMode=yes \
  -o ConnectTimeout=8 root@forestsector.local.timo.be
```

Run the commands below on the Proxmox host, not on the local workstation.
If SSH authentication fails, request an authorized login/key path rather than
installing keys or changing SSH configuration.

## Preflight

Before either mutation, inspect live state:

```bash
pvecm status
pvesh get /nodes --output-format json
ha-manager status
pvesh get /cluster/ha/status/current --output-format json
pvesh get /cluster/resources --type vm --output-format json
ha-manager help crm-command disarm-ha
ha-manager help crm-command arm-ha
```

Confirm cluster name `Lyoko`, quorum, and all expected nodes online. Inspect guest
locations and actual running/stopped states. Stop for unexpected offline nodes,
active fencing/recovery/migration, stale HA status, or conflicting maintenance.
Do not automatically fix these conditions as part of a cable swap.

The supported commands were verified with `pve-ha-manager 5.2.8`. Check their
availability on every invocation; use the installed `man ha-manager` documentation
if behavior differs. Do not emulate missing commands by disabling HA daemons.

## Disarm for a cable swap

1. Complete preflight and confirm that the user requested disarming. If already
   fully disarmed in `freeze` mode, verify the state and report it without
   submitting another command. If disarmed in `ignore` mode, or a transition is
   pending, report that condition without changing modes or queuing an opposite action.
2. Before requesting disarm, save the pre-disarm baseline on `forestsector` at
   `/var/lib/proxmox-ha-maintenance/active.json`, so a later Copilot session can
   retrieve it. Use a root-owned directory and file with modes `0700` and `0600`.
   Include cluster name, capture time, and each VM and container's ID, type, node,
   and actual status from a successful `/cluster/resources --type vm` response.
   Read the file back and verify it is complete, has unique guest IDs, and matches
   the fresh preflight. Use exclusive creation; never overwrite an existing active
   record. If one already exists, or capture or verification fails, stop and
   reconcile with the user rather than replacing it.
3. Request the documented, non-migrating maintenance mode:

   ```bash
   ha-manager crm-command disarm-ha freeze
   ```

4. Read `ha-manager status` and the structured HA status every five seconds,
   for up to two minutes. Success requires the fencing entry's `armed-state`
   to be exactly `disarmed`, with all expected nodes still online and their LRM
   watchdogs reported released. **`disarming` is not safe for unplugging cables.**
5. Check actual guest states/locations against the saved pre-disarm baseline.
   Report readiness only after disarming is complete; explain that running guests
   remain running, but their network access will drop during the cable swap.
6. Leave HA disarmed until the user says maintenance is complete and requests
   re-arming. Remind them that protection is paused cluster-wide. Do not schedule
   automatic re-arming or re-arm merely because an SSH session reconnects.

If the transition times out or a read/command fails, report the last verified
state and that cable removal is **not yet confirmed safe**. Inspect CRM/LRM logs
and pending operations rather than claiming success, stopping watchdog services,
or automatically reversing the request.

## Re-arm after maintenance

1. Complete preflight again. Require stable restored connectivity, all expected
   nodes online and quorum. If already fully armed, verify and report that without
   another command; report any remaining active baseline for reconciliation.
   If disarming is still pending, wait for it to finish; do not enqueue the
   opposite action into an unresolved transition.
2. Read the original pre-disarm baseline from
   `forestsector:/var/lib/proxmox-ha-maintenance/active.json` and compare it with
   fresh guest resources, including IDs, types, states, and locations. A fresh
   preflight is **not** a replacement baseline. If the record is missing,
   unreadable, invalid, for a different cluster, or any guest is added, missing,
   moved, or changed state unexpectedly, stop and reconcile with the user before
   re-arming. Re-arming with an unreachable node can trigger fencing and recovery.
   Confirm that the user requested re-arming.
3. Request re-arming:

   ```bash
   ha-manager crm-command arm-ha
   ```

4. Read live HA status every five seconds for up to two minutes. Require
   `armed-state: armed`, an active CRM watchdog, and active LRM watchdogs on the
   expected active nodes. Investigate existing maintenance/idle states without
   clearing them automatically.
5. Recheck actual guest states/locations against the original baseline and report
   whether HA protection is restored. Only after armed status and guest checks
   succeed, archive the active baseline on `forestsector` under a unique name in
   the same directory, without overwriting an existing record. Keep it active if
   anything is unresolved. Surface timeouts, unexpected changes, or partially
   restored protection explicitly; never equate command acceptance with completion.

## Gotchas

- **Fencing is the host reset.** Losing the Corosync quorum while HA is armed can
  deliberately reboot the host even though its power supply remains healthy.
- **Do not extend watchdog timeouts or force quorum for cable swaps.** Fencing
  timing protects against duplicate guest instances on different hosts.
- **Do not stop `watchdog-mux`, unload `softdog`, or edit HA implementation files.**
  Closing an armed watchdog incorrectly can itself trigger a reset.
- **Node maintenance is not equivalent to this procedure.** It can migrate guests;
  `disarm-ha freeze` leaves them in place and releases HA watchdogs cluster-wide.
- **Freeze is temporary protection suspension, not permanent HA removal.**
  Do not change HA resource definitions, enable `ignore` mode, or manually
  start another copy of a guest on a different node.

## References

- Local authoritative documentation: `man ha-manager`, especially
  "Disarming HA for Cluster Maintenance" and "Fencing Status".
- [Proxmox HA documentation](https://pve.proxmox.com/pve-docs/chapter-ha-manager.html)
