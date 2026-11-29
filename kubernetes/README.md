
# Homelab Kubernetes Cluster on Talos Linux

This folder contains the configuration and resources for managing my personal homelab's Kubernetes cluster, which is deployed on Talos Linux.
Talos Linux is a secure, immutable, and minimal operating system designed specifically for running Kubernetes.

## Vaultwarden Secret Management

`utilities/bitwarden/vaultwarden-secrets/` syncs Vaultwarden Logins into
`shared-credentials`; Reflector copies them to allowed namespaces. See the
[operating notes](utilities/bitwarden/vaultwarden-secrets/README.md) and
[bootstrap recovery instructions](cluster-bootstrap/secret-bootstrap/README.md).

## Installing Talos Linux

Run the following from `kubernetes/talos/` when creating a **new** cluster.
Replace the IP address with that of the first node. For an existing cluster,
do not generate new secrets or bootstrap again; see Updating Existing Nodes.

```bash
umask 077
talosctl gen secrets

# Generating configs for the controlplane node william
talosctl gen config --output controlplane-william.yaml \
  --output-types controlplane \
  --with-secrets secrets.yaml \
  --config-patch @base-config.yaml \
  --config-patch-control-plane @controlplane-config.yaml \
  --config-patch @william-patch.yaml \
  sectorfive https://10.10.10.30:6443

# Generating configs for the controlplane node skidbladnir
talosctl gen config --output controlplane-skidbladnir.yaml \
  --output-types controlplane \
  --with-secrets secrets.yaml \
  --config-patch @base-config.yaml \
  --config-patch-control-plane @controlplane-config.yaml \
  --config-patch @skidbladnir-patch.yaml \
  sectorfive https://10.10.10.30:6443

# Generating configs for the controlplane node manta
talosctl gen config --output controlplane-manta.yaml \
  --output-types controlplane \
  --with-secrets secrets.yaml \
  --config-patch @base-config.yaml \
  --config-patch-control-plane @controlplane-config.yaml \
  --config-patch @manta-patch.yaml \
  sectorfive https://10.10.10.30:6443

# Generating configs for the worker node yumi
talosctl gen config --output worker-yumi.yaml \
  --output-types worker \
  --with-secrets secrets.yaml \
  --config-patch @base-config.yaml \
  --config-patch @yumi-patch.yaml \
  --config-patch @yumi-patch-localstorage.yaml \
  sectorfive https://10.10.10.30:6443

# Generating talosconfig file
talosctl gen config \
  --with-secrets secrets.yaml \
  --output-types talosconfig \
  -o talosconfig \
  sectorfive https://10.10.10.30:6443

# Applying config to the first controlplane node & then bootstrapping cluster
talosctl apply-config --insecure -n 10.10.10.30 --file controlplane-william.yaml
talosctl bootstrap -n 10.10.10.30 -e 10.10.10.30 --talosconfig talosconfig

# Get kubeconfig file
talosctl kubeconfig --nodes 10.10.10.30 -e 10.10.10.30 --talosconfig ./talosconfig
```

Yumi's, William's, Manta's and Skidbladnir's `eth0` interfaces use DHCP; UniFi
must reserve `10.10.10.7`, `10.10.10.30`, `10.10.10.31` and `10.10.10.32` for
their respective MAC addresses. The host resolver configuration and Kubernetes
VIPs remain independent of DHCP.

The generated `worker-yumi.yaml` and `controlplane-*.yaml` files are ignored by
Git and can contain stale static networking. The bootstrap playbook applies
existing generated control-plane files and does not regenerate them. Regenerate
and review them from current patches before installation or recovery.

`controlplane-config.yaml` is passed with `--config-patch-control-plane` rather than
`--config-patch`, because `gen config` renders every output type internally and its
`$patch: delete` of the control-plane taint fails against the worker config.

## Updating Existing Nodes

Reuse the existing cluster's `secrets.yaml` with `--with-secrets`; never run
`talosctl gen secrets` or `talosctl bootstrap` for a routine update. Generate
each full config as above with a new, ignored output filename, such as
`controlplane-skidbladnir-candidate.yaml`, without `--force`. Set `umask 077`
and keep both old and new files private because they contain credentials.
Review the entire server-side dry-run diff before applying: regenerating from
patches can overwrite changes that exist only in the live configuration.
Replace an existing generated file only after reviewing and safely backing it up.

Do **not** use `talosctl patch machineconfig` to move a pre-1.14 node onto these
configs: the Talos 1.14 documents (`KubeletConfig`, `UnattendedInstallConfig`,
`SysctlConfig`, `ResolverConfig`, `KubeClusterConfig`, `KubeAPIServerConfig`, `KubeNodeConfig`)
conflict with the equivalent `v1alpha1` fields that a pre-1.14 node still carries, and patching
appends to list fields such as `certSANs`, `addresses`, `routes` and `nameservers` instead of
replacing them.

Validate and test the candidate before applying it permanently:

```bash
talosctl validate --mode metal --config controlplane-skidbladnir-candidate.yaml
talosctl apply-config --dry-run -n 10.10.10.32 --file controlplane-skidbladnir-candidate.yaml
# Reverts after the timeout if no other config update is applied.
talosctl apply-config --mode=try --timeout=3m -n 10.10.10.32 --file controlplane-skidbladnir-candidate.yaml
```

Applying a config always restarts the `kube-apiserver` static pod, so roll one node at a time and
wait for `talosctl get machinestatus` to report `ready: true` before moving on.

## Warning: Kubelet TLS CSR During Bootstrap

During the initial bootstrap the first control plane node may appear unhealthy in Talos
with a kubelet TLS error (see [kubelet-csr diagnostic](https://talos.dev/diagnostic/kubelet-csr)).
This happens because `rotate-server-certificates` is enabled, but the
`kubelet-serving-cert-approver` is not yet running, so the kubelet-serving CSR remains Pending.

Resolution:

1. Deploy the metrics-server (the kubelet-serving-cert-approver is included alongside it in the metrics-server folder).
2. Wait a few seconds for the controller to approve the pending CSR.
3. Re-check node health in Talos; status will report healthy once the serving certificate is issued.

Quick checks:

```bash
kubectl get csr
```

Deploy:

```bash
kubectl apply -k kubernetes/metrics-server/
```

## Adding Additional Nodes

To add more nodes to your Talos cluster, generate the appropriate configuration file for the new node as shown above. Then, apply the configuration to the new node by running:

```bash
talosctl apply-config --insecure -n <NEW_NODE_IP> --file <NEW_NODE_CONFIG>.yaml
```

Replace `<NEW_NODE_IP>` with the IP address of the node you want to add, and `<NEW_NODE_CONFIG>.yaml` with the corresponding configuration file for that node.

## iSCSI volumes

Plex, Jellyfin and Tunarr keep their state on iSCSI volumes served by TrueNAS
(`10.10.10.2:3260`). The **in-tree** `spec.iscsi` plugin these used to rely on is
deprecated by Kubernetes and broken by Talos 1.14 workload isolation
(`SecurityProfileConfig` with `workloadIsolation: true`, now enabled on every node): the
kubelet then runs in its own PID namespace and can no longer reach the host `iscsid`.
Those PersistentVolumes now use `spec.csi` against
[democratic-csi](https://github.com/democratic-csi/democratic-csi) instead — see
`kubernetes/democratic-csi/`, installed from its Helm chart through Kustomize's
`helmCharts:`. The driver runs in **`node-manual`** mode: it only performs the
node-side attach/mount of volumes that already exist on TrueNAS, so it needs no
TrueNAS API key and no controller — its entire config is `driver: node-manual`,
inline in `democratic-csi-values.yaml`. Targets stay hand-managed on TrueNAS
exactly as before; the PVs carry the portal, IQN and LUN.

On Talos, `iscsid` runs as the `ext-iscsid` extension service in its own mount
namespace, so the node plugin is configured with `ISCSIADM_HOST_STRATEGY: chroot` and
`ISCSIADM_HOST_PATH: /usr/local/sbin/iscsiadm`. Every `iscsiadm` call therefore runs as
`chroot /host /usr/local/sbin/iscsiadm`, using the host's own `/etc/iscsi` and
`/var/lib/iscsi` through the chart's `/` hostPath, and reaches `iscsid` over its
netns-scoped socket because the pod has `hostNetwork: true`.

The alternative `nsenter` strategy must **not** be used here. It locates `iscsid` with
`pgrep iscsid` and enters its namespaces, but under `workloadIsolation: true` `hostPID`
only exposes the sandbox's PID namespace (PID 1 is `sandboxd`), so `pgrep` finds nothing
and every `iscsiadm` call fails.

Do **not** hostPath-mount `/etc/iscsi` or `/var/lib/iscsi` into the node plugin: they
exist in the Talos host root but not in the kubelet's mount namespace, where hostPath
volumes are resolved, so the pods would never leave `ContainerCreating`.

`kubernetes-csi/csi-driver-iscsi` was evaluated as an alternative — Talos names it
first in the 1.14 release notes — but it is self-declared **Alpha**, has no tagged
release, no Helm chart, and is published only as
`gcr.io/k8s-staging-sig-storage/iscsiplugin:canary`, so it cannot be pinned.

`base-config.yaml` sets `workloadIsolation: true`. The setting only takes effect when
the affected services start, so `talosctl patch mc` alone is not enough despite its
`Applied configuration without a reboot` message — reboot each node afterwards, one at a
time, and confirm a `sandboxd` service appears in `talosctl -n <ip> services`.

> [!WARNING]
> Plex and Jellyfin store sqlite databases on these volumes and are known to corrupt
> them on NFS-backed storage. Any migration must keep block-level iSCSI semantics.

### Cutting a volume over to CSI

`spec.persistentvolumesource` on a PV and `spec.storageClassName` on a PVC are both
immutable, so `kubectl apply` cannot convert an existing volume in place — the pair has
to be recreated. The reclaim policy is `Retain`, so deleting them never touches the
zvol, and democratic-csi only formats a device that is not already formatted, so the
existing ext4 filesystem and its data survive untouched. Snapshot the zvols on TrueNAS
first anyway.

```bash
kubectl -n mediaplayback scale deployment/<service> --replicas=0
kubectl -n mediaplayback delete pvc <service>-pvc
kubectl delete pv <service>-pv
kubectl apply -k kubernetes/mediaplayback/<service>/
kubectl -n mediaplayback rollout status deployment/<service>
```

Deployments that consume these volumes carry the `homelab.io/iscsi-workload: "true"`
label. `.github/workflows/iscsi-kubernetes.yaml` discovers workloads purely by that
label, so they can be scaled down cleanly before a TrueNAS restart and scaled back up
afterwards. Opting a workload in or out is a matter of adding or removing the label —
and it keeps working once the volumes become ordinary CSI-backed PVC references.

## CrowdSec

`kubernetes/crowdsec/` deploys the official `crowdsecurity/crowdsec` Helm chart
alongside Traefik, and Traefik enforces its ban decisions via the
[Traefik CrowdSec bouncer plugin](https://github.com/maxlerebourg/crowdsec-bouncer-traefik-plugin)
on the `websecure` and `jellyfin` entrypoints. See the inline comments in
`kubernetes/crowdsec/crowdsec-values.yaml`,
`kubernetes/crowdsec/kustomization.yaml`, and
`kubernetes/cluster-bootstrap/secret-bootstrap/crowdsec-secrets.env.template` for the full architecture,
the bouncer API key setup, and collections notes.

> [!IMPORTANT]
> Ensure `crowdsec-secrets` is reflected to `crowdsec` and `traefik` before
> enabling the `crowdsec-bouncer` middleware. See
> [bootstrap recovery instructions](cluster-bootstrap/secret-bootstrap/README.md) if needed.

## Jellyfin external access (isolated entrypoint)

`kubernetes/traefik/traefik-values.yaml` defines a dedicated `jellyfin` Traefik
entrypoint (internal port `8096`, exposed as port `8096` on the
`traefik-kubevip` Service / `10.10.10.34`) that is kept separate from the
shared `websecure` entrypoint (port `443`). The `jellyfin` IngressRoute
(`kubernetes/mediaplayback/jellyfin/jellyfin-network.yaml`) uses this
entrypoint instead of `websecure`.

This means only Jellyfin — not every IngressRoute — becomes internet-reachable
when the router forwards a WAN port to Traefik. On the UniFi router, forward
WAN `443` to `10.10.10.34:8096` only. **Do not** also forward `443` → `443`
(`websecure`), or every other IngressRoute using `websecure` becomes
internet-reachable too.

The `jellyfin` entrypoint has its own TLS (served automatically from the
cluster-wide `TLSStore`'s `defaultCertificate`, same as `websecure`) and its
own copy of the `crowdsec-bouncer`, `secureheaders`, and shared `ratelimit`
middlewares, so it keeps the same protections as `websecure`.

## Order of deployment

With Helm 4, use standalone `kustomize build --enable-helm` if
`kubectl kustomize` fails on `helm version -c` (verified with Kustomize 5.8.1).

### Bootstrap cluster

Restore the ignored inputs described in the
[bootstrap recovery instructions](cluster-bootstrap/secret-bootstrap/README.md)
first. Apply individual components for routine updates.

```bash
kubectl kustomize --enable-helm kubernetes/cluster-bootstrap/ | \
  kubectl apply -f -
```

### Generate certificates

```bash
kubectl apply -k kubernetes/cert-manager/
```

### Configure Traefik

```bash
kubectl apply -k kubernetes/traefik-config/
```

### Deploy the iSCSI CSI driver

Required before any of the mediaplayback services. No prerequisites — the driver
runs in `node-manual` mode and needs no credentials.

```bash
kubectl kustomize --enable-helm kubernetes/democratic-csi/ | \
  kubectl apply -f -
```

### Deploy CrowdSec (after Traefik's namespace exists)

The `crowdsec-secrets` source is in `shared-credentials` and is reflected to
both `crowdsec` and `traefik`. Ensure those namespaces exist and the reflected
Secrets are ready before the `crowdsec-bouncer` middleware is referenced on
Traefik's entrypoints.

```bash
kubectl apply -f kubernetes/traefik/traefik-namespace.yaml

kubectl kustomize --enable-helm kubernetes/crowdsec/ | \
  kubectl apply -n crowdsec -f -

kubectl kustomize --enable-helm kubernetes/traefik/ | \
  kubectl apply -f -
kubectl apply -k kubernetes/traefik/middlewares/
```

Traefik sets `experimental.abortOnPluginFailure: true`: if the CrowdSec plugin
cannot be downloaded or loaded at startup, Traefik exits and Kubernetes restarts
the container with backoff until startup succeeds. This prevents a healthy-looking
Traefik pod from rejecting the Jellyfin router because its plugin is missing.
The setting affects all ingress served by that replica, not just Jellyfin, and
does not restart Traefik for subsequent CrowdSec LAPI outages. Cluster DNS is
retained so the bouncer can resolve the internal CrowdSec service.

### Deploy other resources

```bash
kubectl apply -k kubernetes/<resource>
```

OR

```bash
kubectl kustomize --enable-helm kubernetes/<resource>/ | \
  kubectl apply -f -
```
