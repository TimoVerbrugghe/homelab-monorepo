
# Homelab Kubernetes Cluster on Talos Linux

This folder contains the configuration and resources for managing my personal homelab's Kubernetes cluster, which is deployed on Talos Linux.
Talos Linux is a secure, immutable, and minimal operating system designed specifically for running Kubernetes.

See [Hosted MCP servers](mcp/README.md) for credential provisioning and
Copilot Cloud registration.

For service maps, scoped deployment gates and safe before/after evidence, see
[Verification-first Kubernetes changes](verification.md).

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
(`10.10.10.2:3260`).

Those PersistentVolumes now use `spec.csi` against
[democratic-csi](https://github.com/democratic-csi/democratic-csi) instead — see
`kubernetes/democratic-csi/`, installed from its Helm chart through Kustomize's
`helmCharts:`. The driver runs in **`node-manual`** mode: it only performs the
node-side attach/mount of volumes that already exist on TrueNAS, so it needs no
TrueNAS API key and no controller — its entire config is `driver: node-manual`,
inline in `democratic-csi-values.yaml`. Targets stay hand-managed on TrueNAS
exactly as before; the PVs carry the portal, IQN and LUN.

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
