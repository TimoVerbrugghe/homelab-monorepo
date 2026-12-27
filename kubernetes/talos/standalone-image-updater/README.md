# Standalone AdGuard image updates

This CronJob checks the Docker Hub `adguard/adguardhome:latest` manifest every
six hours and updates the standalone test VM's Talos `ContainerConfig` to
`latest@sha256:<digest>` only when the digest changes. Talos pulls the new image
before replacing the container; a single instance still has a brief interruption.
The job fails if the registry, Talos API, config verification or health check
fails, and Kubernetes retries failed jobs. The job checks that the running,
healthy container actually uses the requested digest, including on retries.
It does not automatically roll back an unhealthy image.

The job runs in `upgrade-notification`, not on the standalone VM. It needs the
Vaultwarden Login `standalone-test-talosconfig` reflected into that namespace as
the Secret `standalone-test-talosconfig` with key `config`. The credential has
Talos administrator access: update the vault item if it is rotated. The CLI
binary comes from a read-only Kubernetes image volume, requiring image-volume
support on the Kubernetes nodes.

The VM endpoint is currently `10.10.10.180`; it is a DHCP lease, not a
reservation. If it changes, update the CronJob, the Talos configuration and
AdGuard's DNS bind address. Do not assign `.180` permanently without resolving
its existing William bootstrap inventory reference.

Inspect scheduled or failed runs with:

```bash
kubectl -n upgrade-notification get cronjob standalone-adguard-image-updater
kubectl -n upgrade-notification get jobs -l app.kubernetes.io/name=standalone-adguard-image-updater
kubectl -n upgrade-notification logs job/<job-name>
```

Portainer does not manage these Talos Containers. A Docker API translator is
experimental: Finch listed this container without a usable name and its logs
endpoint failed. Do not expose its containerd socket as a management endpoint
or use it to change Talos-managed container lifecycle.

## Standalone Talos upgrades

The existing `update-talos-machines.yaml` workflow targets the Kubernetes
cluster. Adapting it for future standalone Odd and Ulrich VMs requires an
independent Talos credential and direct endpoint for each VM, `--drain=false`,
the appropriate per-machine Image Factory schematic, and no Kubernetes upgrade
step. The workflow currently masks node upgrade failures; fix that before
reusing it. No standalone OS upgrade automation is configured here.
