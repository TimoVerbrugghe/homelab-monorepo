#!/usr/bin/env python3
"""Update a Talos ContainerConfig to the digest currently tagged latest."""

import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

IMAGE = "docker.io/adguard/adguardhome:latest"
REPOSITORY = "adguard/adguardhome"
NAME = "adguardhome"
TALOSCTL = "/talosctl-image/talosctl"
NODE = os.environ.get("TALOS_NODE", "10.10.10.180")
CONFIG = "/talosconfig/config"
ACCEPT = ", ".join(
    (
        "application/vnd.oci.image.index.v1+json",
        "application/vnd.docker.distribution.manifest.list.v2+json",
        "application/vnd.oci.image.manifest.v1+json",
        "application/vnd.docker.distribution.manifest.v2+json",
    )
)


def talos(*args):
    command = [TALOSCTL, "--talosconfig", CONFIG, "-n", NODE, "-e", NODE, *args]
    result = subprocess.run(command, capture_output=True, text=True, timeout=60)
    if result.returncode:
        raise RuntimeError(f"talosctl {args[0]} failed (exit {result.returncode})")
    return result.stdout


def latest_digest():
    url = (
        "https://auth.docker.io/token?service=registry.docker.io"
        f"&scope=repository:{REPOSITORY}:pull"
    )
    with urllib.request.urlopen(url, timeout=30) as response:
        token = json.load(response)["token"]
    request = urllib.request.Request(
        f"https://registry-1.docker.io/v2/{REPOSITORY}/manifests/latest",
        headers={"Authorization": f"Bearer {token}", "Accept": ACCEPT},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
        reported = response.headers.get("Docker-Content-Digest", "")
    digest = "sha256:" + hashlib.sha256(body).hexdigest()
    if reported != digest:
        raise ValueError("registry manifest digest does not match response body")
    return digest


def configured_image():
    config = json.loads(talos("get", "machineconfig", "v1alpha1", "-o", "json"))[
        "spec"
    ]
    matches = []
    for doc in re.split(r"(?m)^---\s*$", config):
        if re.search(r"(?m)^kind: ContainerConfig(?:\s*#.*)?\s*$", doc) and re.search(
            rf"(?m)^name: {re.escape(NAME)}(?:\s*#.*)?\s*$", doc
        ):
            matches.extend(
                re.findall(r"(?m)^image: ([^\s#]+)(?:\s*#.*)?\s*$", doc)
            )
    if len(matches) != 1:
        raise ValueError("expected exactly one AdGuard ContainerConfig image")
    if matches[0] != IMAGE and not re.fullmatch(
        re.escape(IMAGE) + r"@sha256:[0-9a-f]{64}", matches[0]
    ):
        raise ValueError("AdGuard image differs from the managed latest tag")
    return matches[0]


def container_status():
    return json.loads(talos("get", "containerstatuses", NAME, "-o", "json"))["spec"]


def wait_healthy(digest, previous_generation=None):
    for _ in range(60):
        status = container_status()
        replaced = (
            previous_generation is None
            or status["generation"] > previous_generation
        )
        if (
            replaced
            and status["state"] == "running"
            and status.get("health") == "healthy"
            and status.get("image") == digest
        ):
            return
        time.sleep(5)
    raise RuntimeError("AdGuard did not become healthy within five minutes")


def main():
    digest = latest_digest()
    desired = IMAGE + "@" + digest
    current = configured_image()
    if current == desired:
        print("AdGuard already uses the latest registry digest.")
        wait_healthy(digest)
        return
    generation = container_status()["generation"]
    patch = json.dumps(
        {
            "apiVersion": "v1alpha1",
            "kind": "ContainerConfig",
            "name": NAME,
            "image": desired,
        }
    )
    talos("patch", "machineconfig", "--patch", patch)
    if configured_image() != desired:
        raise RuntimeError("Talos did not persist the requested image")
    wait_healthy(digest, generation)
    print(f"AdGuard updated to {desired} and is healthy.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"AdGuard update failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
