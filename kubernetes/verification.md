# Verification-first Kubernetes changes

Use the [deployment and hardening baseline](../.github/instructions/kubernetes-deployment-best-practices.instructions.md)
as the canonical manifest policy. This procedure adds evidence, not permission to
operate production. Diagnosis, read-only verification and proposed changes do not
authorize apply, delete, restart, scale, rollback or automatic remediation.

## Generate the map, do not maintain a second inventory

`.github/scripts/verify_k8s.py` renders one selected Kustomize directory, including
nested Helm charts, then derives object identities, workloads, Service selectors
and health associations from that exact render. Nested selections such as
`mediaplayback/plex` are supported; traversal, shell syntax and symlink escapes
are rejected. An empty render is an error.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r .github/scripts/requirements.txt
umask 077
EVIDENCE="$(mktemp -d)"
.venv/bin/python .github/scripts/verify_k8s.py render \
  --resource mediaplayback/plex --output "$EVIDENCE/rendered.yaml"
.venv/bin/python .github/scripts/verify_k8s.py map \
  --manifest "$EVIDENCE/rendered.yaml" > "$EVIDENCE/map.json"
```

Rendering and mapping require no cluster credentials. Rendering needs `kubectl`
and, for charts, `helm`; remote resources/charts may require network access.
Missing local secret-generator inputs fail rather than being replaced with dummy
credentials. Keep rendered YAML private: it can contain Secrets, inline
credentials and generated configuration. Never commit it, upload it as an
artifact, print it to shared logs, or replace production secret inputs just to
make a render succeed. The generated JSON contains identities and coverage gaps,
not Secret data, environment values or URLs.

Gatus associations come from `utilities/gatus/endpoints.yaml`, using exact
`service.namespace.svc[.cluster.local]` hostnames and Service ports, not friendly
names or substring matches. Selectors link only workloads in the same namespace.
External hosts, ingress URLs, DNS/ping checks and ambiguous/missing associations
are not guessed. Services without explicit namespaces cannot be associated with
a namespace-qualified endpoint; kubectl still resolves their identities in the
current kubeconfig namespace. Inspect the map before proceeding.

## Before, during and after

1. **Before editing:** record the intended behavior, selected directory, base
   revision, expected failure and acceptance evidence. Generate the base map;
   preserve existing hardening exceptions and review the rendered identities.
   Reproduce the problem with a fixture first. If live reads are separately
   authorized, capture a baseline using the read-only command below. Otherwise
   label live baseline evidence **not run**, not passed.
2. **During development:** change the minimum inputs, regenerate the candidate
   render/map, compare the affected identities and run the offline suite.
   Review the candidate privately; use client dry-run/schema validation and,
   only with permission and appropriate credentials, the server dry-run from
   the canonical baseline. A green fixture suite is not deployment evidence.
3. **After review:** persist the change through a feature branch and PR to
   `main`. Apply/delete require a separate explicit operational decision; use
   the manual deployment workflow for already-reviewed changes. It renders once
   and uses the same private file for mutation and verification. PR/push events
   run only credential-free tests, never deployments.
4. **After an authorized operation:** retain the workflow summary, revision,
   action, map and verification JSON. Compare before/after behavior, state what
   failed and which checks were skipped/unavailable. A failed gate stops the
   workflow; it does not restart workloads, rerun jobs, roll back or repair
   production. Propose remediation for separate approval.

Offline checks:

```bash
.venv/bin/python -m unittest discover -s .github/scripts/tests -v
yamllint .github/workflows/deploy-k8s-resource.yaml
```

The following command performs **only reads**, despite `--action apply` naming
the state to verify. Use it for an authorized baseline and again after an
authorized apply; save separate evidence files. It does not apply the manifest:

```bash
.venv/bin/python .github/scripts/verify_k8s.py verify \
  --action apply --manifest "$EVIDENCE/rendered.yaml" \
  --timeout 600 > "$EVIDENCE/before.json"
```

After an authorized delete, `verify --action delete` checks that each exact
rendered identity is absent. It never waits for healthy workloads or reads
Gatus. Finalizers/still-present objects time out; Kubernetes read/authentication
errors fail instead of being interpreted as absence. This verifies deletion of
the rendered objects, not garbage collection of every dependent object or
deletion of previously pruned/renamed manifests.
If deleting a CRD makes a selected custom kind undiscoverable, discovery errors
fail the gate rather than being treated as proof of absence.

## Evidence semantics and limits

| Evidence | Gate |
| --- | --- |
| Deployment | Current generation observed; desired updated/total/available replicas agree. |
| StatefulSet | Current generation observed; all replicas ready and updated; revisions agree. |
| DaemonSet | Current generation observed; desired nodes updated, ready and available; none misscheduled. |
| Job | `Complete=True`; `Failed=True` fails immediately. Existing completed Jobs are not rerun. |
| Pod | Ready or successfully completed; failed Pods fail immediately. |
| CronJob | Presence only; execution **skipped**. Never creates a Job to test the schedule. |
| Zero replicas/nodes, suspended Jobs | Availability/execution **skipped**, not passed. |
| OnDelete/partitioned controllers | Existing replicas must be ready; update completion **skipped**, not passed. |
| Other objects/custom controllers | Exact presence only; no application readiness claim. |
| Suitable Gatus endpoint | Fresh successful sample, taken after all selected workloads settle, matching hostname and configured conditions. |

Verification has one 600-second budget across selected objects and mapped health
checks; each kubectl request is bounded to 10 seconds, subprocesses to 15 seconds.
Rendering is bounded to 180 seconds; the manual job is bounded to 25 minutes.
Kubernetes read errors propagate. Required Gatus evidence that is missing, stale,
failed, malformed or inaccessible cannot pass; it is retried only within the
budget. Clock skew or intervals longer than the budget can prevent verification.

The verifier reads Gatus's existing statuses through the authenticated Kubernetes
Service proxy, deriving its address from `utilities/gatus/gatus-service.yaml`.
It does not send new application requests, evaluate a second condition language,
replay application credentials, bypass Gatus authentication or disable TLS.
RBAC must permit `get` on selected resources and the Gatus `services/proxy`
subresource. If Gatus web authentication is added, the proxy may become
unavailable; do not silently downgrade that required evidence.

Gatus owns the actual probes, timeouts, conditions and alert thresholds.
This gate requires one fresh successful evaluation, not the alerting
failure/recovery threshold or a full end-to-end user journey. The status API
does not attest the complete URL/configuration or deployed revision; keep Gatus
configuration deployed and review config drift. Disabled/non-GET/conditionless
checks are explicitly skipped. Unsupported/custom kinds and config-only changes
may therefore have presence evidence but no runtime evidence.

Exit zero means all **applicable** required checks succeeded. JSON distinguishes
`verified`, `verified-with-gaps` and `failed`; individual checks distinguish
`passed`, `skipped`, `failed`, `unavailable` and `not_run`. Never describe a gap as
a passed test. The workflow summary preserves the sanitized map/report even when
verification fails. Mutation failures withhold raw command output because
Kubernetes errors can echo secret-bearing patches; inspect privately under
separate authorization. No production operation was needed to test this tooling.

Apply/delete runs share a non-cancelling concurrency group because parent/child
selections can overlap. GitHub may replace pending runs; this is not a FIFO queue
or a lock against other operational workflows. Avoid overlapping operations.
Remove private rendered YAML and kubeconfig files after retaining safe evidence.
