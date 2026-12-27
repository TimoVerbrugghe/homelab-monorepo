# Host-local Docker MCP prototype

This is **not deployed or production-ready**. The host trust and rollout path,
production TLS provisioning and recovery, existing-project paths, and
end-to-end Home Assistant integration still require verification.
Do not replace or enable writes on the existing port 2375 read-only proxy.

The L337 2.3.1 image is extended with Git and a native, stateless Streamable
HTTP MCP endpoint. Nginx communicates with MCP through an unpublished Unix
socket in a shared Docker volume; only nginx publishes ports. Port 8443 requires a
certificate issued by `mcp-client-ca.crt`, and port 2376 requires one issued
by `ha-client-ca.crt`. The latter forwards only container start, stop and
restart POSTs to the unpublished Docker socket proxy. Home Assistant continues
to use the original read proxy for reads and events. Use distinct dedicated
client CAs; trusting a general-purpose CA grants every certificate it issues
the corresponding access.

**MCP access is root-equivalent on the host.** It exposes upstream tools capable
of creating privileged containers, executing commands and changing the host,
not just the restricted `compose_recreate` tool. Client certificate possession
is the authorization boundary; MCP annotations are not approval controls.
The internal Docker network is not an authorization boundary against Docker
administrators or containers that can join it. The raw socket mount is equally
privileged even when mounted read-only. Protect private keys, limit network
access independently, and grant MCP certificates only to trusted admins.

## Proposed host setup

1. Establish authenticated, host-verified access and a protected rollback path.
   On each host choose a persistent absolute `COMPOSE_PROJECT_ROOT` containing
   the projects to manage. It must be mounted at the **same absolute path** in
   the MCP container and host so Docker daemon bind-mount paths remain valid.
   Create it owned by root (the MCP container user) with mode `0700`. Existing files, `.env`,
   referenced paths, permissions and registry credentials must be explicitly
   available; this prototype does not copy them. The MCP container needs write
   access to this directory to maintain managed Git checkouts.
2. Provision `/certs/server.crt`, `/certs/server.key`,
   `/certs/mcp-client-ca.crt`, and `/certs/ha-client-ca.crt` in a protected
   host directory, independently for each host. The server certificate needs
   the actual connection hostname/IP in its SAN. Make the private key readable
   by the nginx container user without making it generally readable. Give each
   client its corresponding trusted server CA, client certificate and key.
   Retain independent secure recovery and rotation procedures.
3. Configure `MCP_BIND_ADDRESS`, `MCP_CERT_DIR`, and `COMPOSE_PROJECT_ROOT`
   outside Git using `docker-mcp.env.template` as a reference, build the image
   from this directory, and start `compose.yaml` with the local env file.
   Bind to the intended private host address, not `0.0.0.0`. This is a separate
   stack; do not modify the existing coreservices stack or its port 2375.
4. Before use, verify CA and hostname validation, failed access without the
   correct client certificate, port exposure, reads through the original
   proxy, authorized lifecycle writes on disposable containers, MCP discovery,
   host identity and actual Compose behavior. Disabling or removing this
   separate stack is the rollback; it must not affect the existing proxy.

Check both endpoints after upgrades or certificate rotation. The Docker and
nginx images and the host-specific certificate lifecycle need an explicit
operational update policy before deployment.

## Contract `homelab-docker-mcp/1`

`POST https://<host>:8443/mcp` uses MCP Streamable HTTP, stateless JSON
responses, and mandatory mTLS. The initialize response advertises server version
`homelab-docker-mcp/1`. Discover and validate the version and tool schema
before enabling any client operation. Explicit user confirmation and admin
authorization are the client's responsibility.

`compose_recreate` requires `project_name`, `project_dir`, and `files` and
accepts optional `services`. Names use lowercase Compose project syntax;
`project_dir` must resolve under `COMPOSE_PROJECT_ROOT`. Files must resolve
within that project directory. Every existing container bearing the project
label must have exactly matching Compose working-directory and config-file
labels; absent, unmanaged or ambiguous projects are rejected. Git URLs
are rejected for this operation: use the managed checkout's local path.
It executes `docker compose ...
up -d --force-recreate`, without `--renew-anon-volumes` or `--remove-orphans`.
For selected services, Compose may also recreate dependencies.

The MCP response's `content[0].text` contains JSON with `returncode`, `stdout`,
`stderr`, and `truncated`; a nonzero return code is failure. Input errors have
`isError: true`. Treat a timeout or disconnect as an **unknown outcome** and
reconcile manually, not as a failure safe to retry. Local tests mock the Docker
daemon and subprocess: they do not establish live host behavior.

`compose_git_create` requires `project_name`, `repo_url`, `ref`, and
`compose_file`. It accepts only uncredentialed public GitHub HTTPS `.git`
repositories, branch/tag names, and relative file paths. It refuses an
existing project directory or any existing container, network or volume with
that Compose project label, and serializes custom operations per project with a
local lock.
It clones into `<root>/<project_name>/checkout` and records non-secret source
information in `<root>/<project_name>/source.json`. Its result has the same
CLI fields plus `source` containing `project_dir`, `files`, source descriptor,
commit, and state. A successful Compose command sets state `active`; failure,
interruption or disconnect may leave state `pending`. Never automatically
retry or delete a pending project: inspect the Docker resources and checkout,
and reconcile manually before another operation. The checkout and source
record must survive image and container replacement.

For managed project recreation, the source record must be active, its checkout
commit unchanged and tracked files clean. The record is marked pending while
recreation is in flight, returning to active only after successful completion.
This does not update a branch or deploy changed Git content: Git updates,
private Git credentials, automatic reconciliation and project deletion are
not implemented. Locks and ownership checks govern only these custom tools;
upstream L337 tools can bypass them and must be restricted to trusted admins.

## Local checks

```bash
podman build -t localhost/homelab-docker-mcp:dev docker/docker-mcp
podman run --rm --entrypoint /app/.venv/bin/python \
  -v "$PWD/docker/docker-mcp/test_server.py:/tmp/test_server.py:ro" \
  localhost/homelab-docker-mcp:dev /tmp/test_server.py
```

An isolated Docker-in-Docker daemon inside Podman was also used to verify
real Git creation, a host-shared bind mount, container lifecycle and log/event
reads, mTLS denials, and force recreation preserving anonymous volumes and
orphan containers. Replacing and independently restarting the MCP, TLS and
administrative proxy containers retained the Git checkout and source record.
A failed clone stayed pending and could not be replayed. These checks do not
validate production host access or deployment. Manual recovery was exercised
only with a synthetic pending record and isolated project; production recovery
still requires case-by-case inspection and has no automated procedure.
