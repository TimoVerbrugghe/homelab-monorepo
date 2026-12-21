#!/usr/bin/env python3
"""Render a selection once; derive its verification map and read-only evidence."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

import yaml


ROOT = Path(__file__).resolve().parents[2]
GATUS = ROOT / "kubernetes/utilities/gatus"
CONTROLLERS = {"Deployment", "StatefulSet", "DaemonSet"}


class VerificationError(Exception):
    pass


def command(args, timeout):
    try:
        result = subprocess.run(
            args, capture_output=True, text=True, timeout=timeout, check=False
        )
    except subprocess.TimeoutExpired as exc:
        raise VerificationError("command timed out") from exc
    except OSError as exc:
        raise VerificationError("could not execute required command") from exc
    if result.returncode:
        # Rendered manifests, kubectl error bodies and Gatus results may contain secrets.
        raise VerificationError(f"command failed (exit {result.returncode}); output withheld")
    return result.stdout


def documents(path):
    try:
        with Path(path).open() as source:
            docs = [doc for doc in yaml.safe_load_all(source) if doc is not None]
    except yaml.YAMLError as exc:
        raise VerificationError("invalid YAML; details withheld") from exc
    if not docs or any(not isinstance(doc, dict) for doc in docs):
        raise VerificationError("expected non-empty Kubernetes object documents")
    return docs


def selection(resource, root=ROOT):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*(/[a-z0-9][a-z0-9-]*)*", resource):
        raise VerificationError("resource must be a relative Kubernetes directory name")
    base = (root / "kubernetes").resolve()
    path = (base / resource).resolve()
    if not path.is_relative_to(base):
        raise VerificationError("resource escapes the Kubernetes directory")
    if not any((path / name).is_file() for name in ("kustomization.yaml", "kustomization.yml")):
        raise VerificationError("selected directory has no kustomization")
    return path


def render(resource, output):
    path = selection(resource)
    rendered = command(["kubectl", "kustomize", str(path), "--enable-helm"], 180)
    # Validate before saving; the caller must keep this credential-bearing file private.
    with tempfile.TemporaryDirectory() as directory:
        candidate = Path(directory) / "rendered.yaml"
        candidate.write_text(rendered)
        objects(candidate)
    Path(output).touch(mode=0o600, exist_ok=True)
    Path(output).chmod(0o600)
    Path(output).write_text(rendered)


def identity(obj):
    metadata = obj.get("metadata", {})
    if not all(isinstance(obj.get(key), str) and obj[key] for key in ("apiVersion", "kind")):
        raise VerificationError("object requires apiVersion and kind")
    if (
        not isinstance(metadata, dict)
        or not isinstance(metadata.get("name"), str)
        or not metadata["name"]
    ):
        raise VerificationError("object requires metadata.name (generateName is not supported)")
    ref = {
        "apiVersion": obj["apiVersion"],
        "kind": obj["kind"],
        "metadata": {"name": metadata["name"]},
    }
    if metadata.get("namespace"):
        ref["metadata"]["namespace"] = metadata["namespace"]
    return ref


def objects(path):
    result = documents(path)
    seen = set()
    for obj in result:
        ref = identity(obj)
        if obj["kind"].endswith("List"):
            raise VerificationError("List objects must be flattened before verification")
        key = json.dumps(ref, sort_keys=True)
        if key in seen:
            raise VerificationError("duplicate rendered object identity")
        seen.add(key)
    return result


def pod_labels(obj):
    if obj["kind"] == "Pod":
        return obj["metadata"].get("labels", {})
    spec = obj.get("spec", {})
    if obj["kind"] == "CronJob":
        spec = spec.get("jobTemplate", {}).get("spec", {})
    return spec.get("template", {}).get("metadata", {}).get("labels", {})


def is_workload(obj):
    return obj["kind"] in {
        "apps/v1": CONTROLLERS,
        "batch/v1": {"Job", "CronJob"},
        "v1": {"Pod"},
    }.get(obj["apiVersion"], set())


def service_key(obj):
    meta = obj["metadata"]
    return meta.get("namespace"), meta["name"]


def endpoint_service(endpoint):
    url = urlsplit(str(endpoint.get("url", "")))
    if url.scheme not in {"http", "https"} or not url.hostname:
        return None
    match = re.fullmatch(r"([a-z0-9-]+)\.([a-z0-9-]+)\.svc(?:\.cluster\.local)?", url.hostname)
    if not match:
        return None
    return match[2], match[1]


def load_endpoints(path):
    endpoints = documents(path)[0].get("endpoints")
    if not isinstance(endpoints, list):
        raise VerificationError("Gatus config requires an endpoints list")
    seen = set()
    for endpoint in endpoints:
        if (
            not isinstance(endpoint, dict)
            or not isinstance(endpoint.get("name"), str)
            or not isinstance(endpoint.get("group", ""), str)
            or not isinstance(endpoint.get("url"), str)
            or not isinstance(endpoint.get("conditions", []), list)
            or any(not isinstance(c, str) for c in endpoint.get("conditions", []))
        ):
            raise VerificationError("invalid Gatus endpoint definition; details withheld")
        key = endpoint.get("group", ""), endpoint["name"]
        if key in seen:
            raise VerificationError("duplicate Gatus endpoint group/name")
        seen.add(key)
        try:
            urlsplit(endpoint["url"]).port
        except ValueError as exc:
            raise VerificationError("invalid Gatus endpoint URL; details withheld") from exc
    return endpoints


def verification_map(objs, endpoints):
    services = [obj for obj in objs if obj["kind"] == "Service" and obj["apiVersion"] == "v1"]
    workloads = [obj for obj in objs if is_workload(obj)]
    health = []
    service_map = []
    for service in services:
        key = service_key(service)
        selector = service.get("spec", {}).get("selector", {})
        linked = [
            identity(workload) for workload in workloads
            if service_key(workload)[0] == key[0]
            and selector
            and all(pod_labels(workload).get(k) == v for k, v in selector.items())
        ]
        matches = []
        for endpoint in endpoints:
            if endpoint_service(endpoint) != key:
                continue
            url = urlsplit(endpoint["url"])
            port = url.port or (443 if url.scheme == "https" else 80)
            if not any(
                item.get("port") == port and item.get("protocol", "TCP") == "TCP"
                for item in service.get("spec", {}).get("ports", [])
            ):
                continue
            reason = None
            if endpoint.get("enabled", True) is not True:
                reason = "Gatus endpoint disabled"
            elif endpoint.get("method", "GET") != "GET":
                reason = "non-GET endpoint excluded"
            elif not endpoint.get("conditions"):
                reason = "endpoint has no conditions"
            check = {
                "name": endpoint["name"],
                "group": endpoint.get("group", ""),
                "service": identity(service),
                "hostname": url.hostname,
                "status": "skipped" if reason else "required",
                "reason": reason,
            }
            matches.append({"name": check["name"], "group": check["group"]})
            health.append(check)
        service_map.append({
            "service": identity(service),
            "workloads": linked,
            "health": matches,
            "gap": None if matches else "no exact Service DNS/port match in Gatus",
        })
    return {
        "objects": [identity(obj) for obj in objs],
        "workloads": [identity(obj) for obj in workloads],
        "services": service_map,
        "health": health,
    }


def workload_state(obj):
    """Return passed, waiting, failed or skipped; never run a workload."""
    kind, spec, status = obj["kind"], obj.get("spec", {}), obj.get("status", {})
    if obj["metadata"].get("deletionTimestamp"):
        return "waiting", "workload is terminating"
    if kind == "CronJob":
        return "skipped", "schedule exists; no Job triggered or execution verified"
    if kind == "Job":
        if spec.get("suspend") or spec.get("parallelism") == 0:
            return "skipped", "Job suspended or parallelism is zero"
        conditions = status.get("conditions", [])
        if any(c.get("type") == "Failed" and c.get("status") == "True" for c in conditions):
            return "failed", "Job failed"
        if any(c.get("type") == "Complete" and c.get("status") == "True" for c in conditions):
            return "passed", "Job completed"
        return "waiting", "Job has not completed"
    if kind == "Pod":
        if status.get("phase") == "Failed":
            return "failed", "Pod failed"
        ready = status.get("phase") == "Succeeded" or any(
            c.get("type") == "Ready" and c.get("status") == "True"
            for c in status.get("conditions", [])
        )
        return ("passed", "Pod ready or completed") if ready else ("waiting", "Pod not ready")
    if status.get("observedGeneration", 0) < obj["metadata"].get("generation", 1):
        return "waiting", "controller has not observed current generation"
    if kind == "Deployment" and any(
        c.get("type") == "Progressing" and c.get("status") == "False"
        and c.get("reason") == "ProgressDeadlineExceeded"
        for c in status.get("conditions", [])
    ):
        return "failed", "Deployment progress deadline exceeded"
    desired = (
        status.get("desiredNumberScheduled", 0)
        if kind == "DaemonSet" else spec.get("replicas", 1)
    )
    if desired == 0:
        return "skipped", "zero desired replicas/nodes; availability not exercised"
    if kind == "Deployment":
        ready = (
            status.get("updatedReplicas", 0) == desired
            and status.get("replicas", 0) == desired
            and status.get("availableReplicas", 0) == desired
        )
    elif kind == "StatefulSet":
        strategy = spec.get("updateStrategy", {})
        if strategy.get("type") == "OnDelete" or strategy.get("rollingUpdate", {}).get("partition", 0):
            if status.get("readyReplicas", 0) != desired:
                return "waiting", "StatefulSet replicas not ready"
            return "skipped", "replicas ready; OnDelete/partitioned rollout not verified"
        ready = (
            status.get("readyReplicas", 0) == desired
            and status.get("updatedReplicas", 0) == desired
            and bool(status.get("updateRevision"))
            and status.get("currentRevision") == status["updateRevision"]
        )
    else:
        if spec.get("updateStrategy", {}).get("type") == "OnDelete":
            if (
                status.get("numberReady", 0) != desired
                or status.get("numberAvailable", 0) != desired
                or status.get("numberMisscheduled", 0) != 0
            ):
                return "waiting", "DaemonSet pods not ready"
            return "skipped", "pods ready; OnDelete rollout not verified"
        ready = (
            status.get("updatedNumberScheduled", 0) == desired
            and status.get("numberAvailable", 0) == desired
            and status.get("numberReady", 0) == desired
            and status.get("numberMisscheduled", 0) == 0
        )
    return ("passed", "current rollout available") if ready else ("waiting", "rollout incomplete")


def health_state(check, endpoint, statuses, not_before, now):
    matches = [
        item for item in statuses
        if item.get("name") == check["name"] and item.get("group", "") == check["group"]
    ]
    if len(matches) != 1 or not matches[0].get("results"):
        return "unavailable", "Gatus endpoint missing, ambiguous or without results", None
    samples = matches[0]["results"]
    if not isinstance(samples, list) or any(
        not isinstance(item, dict) or not isinstance(item.get("timestamp"), str)
        for item in samples
    ):
        return "unavailable", "Gatus results invalid", None
    try:
        results = [
            (datetime.fromisoformat(item["timestamp"].replace("Z", "+00:00")), item)
            for item in samples
        ]
        timestamp, result = max(results, key=lambda pair: pair[0])
        fresh = not_before <= timestamp <= now
    except (KeyError, TypeError, ValueError):
        return "unavailable", "Gatus timestamp invalid", None
    if not fresh:
        return "unavailable", "no sample taken after workload verification (or clock skew)", timestamp.isoformat()
    conditions = result.get("conditionResults", [])
    if not isinstance(conditions, list) or any(
        not isinstance(c, dict) or not isinstance(c.get("condition"), str) for c in conditions
    ):
        return "unavailable", "Gatus condition results invalid", timestamp.isoformat()
    if (
        result.get("hostname") != check["hostname"]
        or sorted(c.get("condition", "") for c in conditions) != sorted(endpoint["conditions"])
    ):
        return "unavailable", "Gatus hostname/conditions differ from checked-out config", timestamp.isoformat()
    if result.get("success") is True and all(c.get("success") is True for c in conditions):
        return "passed", "fresh Gatus sample satisfied all configured conditions", timestamp.isoformat()
    return "failed", "fresh Gatus sample failed configured conditions", timestamp.isoformat()


class Cluster:
    def __init__(self, directory, deadline):
        self.directory, self.deadline = Path(directory), deadline

    def kubectl(self, args):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise VerificationError("verification deadline exceeded")
        return command(
            ["kubectl", f"--request-timeout={min(10, remaining):.2f}s", *args],
            min(15, remaining),
        )

    def get(self, ref, index, full):
        path = self.directory / f"identity-{index}.json"
        path.write_text(json.dumps(ref))
        output = "json" if full else "jsonpath={.metadata.uid}"
        value = self.kubectl(["get", "-f", str(path), "--ignore-not-found", "-o", output])
        if not value.strip():
            return None
        return json.loads(value) if full else value.strip()

    def health(self):
        service = documents(GATUS / "gatus-service.yaml")[0]
        meta = service["metadata"]
        port = next(p["port"] for p in service["spec"]["ports"] if p.get("name") == "http")
        path = (
            f"/api/v1/namespaces/{meta['namespace']}/services/http:{meta['name']}:{port}"
            "/proxy/api/v1/endpoints/statuses"
        )
        try:
            statuses = json.loads(self.kubectl(["get", "--raw", path]))
        except json.JSONDecodeError as exc:
            raise VerificationError("Gatus returned invalid JSON") from exc
        if not isinstance(statuses, list) or any(not isinstance(s, dict) for s in statuses):
            raise VerificationError("Gatus returned an unsupported status shape")
        return statuses


def verify(objs, endpoints, action, cluster, timeout, interval):
    mapping = verification_map(objs, endpoints)
    checks = [
        {"object": ref, "check": "absence" if action == "delete" else "presence",
         "status": "waiting", "reason": "not yet observed"}
        for ref in mapping["objects"]
    ]
    if action == "apply":
        checks += [
            {"object": identity(obj), "check": "workload", "status": "waiting",
             "reason": "not yet observed"}
            for obj in objs if is_workload(obj)
        ]
        if not mapping["workloads"]:
            checks.append({"check": "workload", "status": "skipped",
                           "reason": "resource-only selection; no supported workload"})
    health_checks = []
    if action == "apply":
        for check in mapping["health"]:
            health_checks.append({**check, "check": "health",
                                  "status": "skipped" if check["reason"] else "waiting"})
        for service in mapping["services"]:
            if service["gap"]:
                health_checks.append({"check": "health", "object": service["service"],
                                      "status": "skipped", "reason": service["gap"]})
        if not health_checks:
            health_checks.append({"check": "health", "status": "skipped",
                                  "reason": "no suitable mapped Gatus endpoint"})
    deadline = time.monotonic() + timeout
    not_before = None
    read_failed = False
    while time.monotonic() < deadline:
        workload_index = len(objs)
        for index, obj in enumerate(objs):
            full = action == "apply" and is_workload(obj)
            try:
                live = cluster.get(identity(obj), index, full)
            except VerificationError as exc:
                checks[index].update(status="failed", reason=str(exc))
                read_failed = True
                break
            exists = live is not None
            done = not exists if action == "delete" else exists
            checks[index].update(status="passed" if done else "waiting",
                                 reason="absent" if not exists else "present")
            if full:
                state, reason = workload_state(live) if exists else ("waiting", "workload missing")
                checks[workload_index].update(status=state, reason=reason)
                workload_index += 1
        settled = all(check["status"] in {"passed", "skipped"} for check in checks)
        if not settled:
            not_before = None
            for check in health_checks:
                if check["status"] != "skipped":
                    check.update(status="waiting", reason="waiting for selected workloads")
                    check.pop("sampled_at", None)
        if any(check["status"] == "failed" for check in checks):
            break
        if settled:
            if not_before is None:
                # Samples must start after every selected workload has settled.
                not_before = datetime.now(timezone.utc)
            required = [check for check in health_checks if check["status"] != "skipped"]
            if required:
                try:
                    statuses = cluster.health()
                except VerificationError as exc:
                    for check in required:
                        check.update(status="unavailable", reason=str(exc), sampled_at=None)
                else:
                    for check in required:
                        endpoint = next(
                            ep for ep in endpoints
                            if ep["name"] == check["name"] and ep.get("group", "") == check["group"]
                        )
                        state, reason, sampled_at = health_state(
                            check, endpoint, statuses, not_before, datetime.now(timezone.utc)
                        )
                        check.update(status=state, reason=reason, sampled_at=sampled_at)
            if all(check["status"] in {"passed", "skipped"} for check in health_checks):
                break
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(interval, remaining))
    for check in checks:
        if check["status"] == "waiting":
            check.update(
                status="not_run" if read_failed else "failed",
                reason="previous Kubernetes read failed" if read_failed else "verification timed out",
            )
    for check in health_checks:
        if check["status"] == "waiting":
            check.update(status="not_run", reason="workload verification failed")
    checks += health_checks
    failed = any(c["status"] not in {"passed", "skipped"} for c in checks)
    return {
        "action": action,
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "health_not_before": not_before.isoformat() if not_before and health_checks else None,
        "outcome": "failed" if failed else (
            "verified-with-gaps" if any(c["status"] == "skipped" for c in checks) else "verified"
        ),
        "checks": checks,
    }


def positive(value):
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("must be a positive number of seconds")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="mode", required=True)
    renderer = subparsers.add_parser("render")
    renderer.add_argument("--resource", required=True)
    renderer.add_argument("--output", required=True, type=Path)
    for mode in ("map", "verify"):
        sub = subparsers.add_parser(mode)
        sub.add_argument("--manifest", required=True, type=Path)
        sub.add_argument("--endpoints", type=Path, default=GATUS / "endpoints.yaml")
        if mode == "verify":
            sub.add_argument("--action", choices=("apply", "delete"), required=True)
            sub.add_argument("--timeout", type=positive, default=600)
            sub.add_argument("--interval", type=positive, default=5)
    args = parser.parse_args()
    try:
        if args.mode == "render":
            render(args.resource, args.output)
            return 0
        objs = objects(args.manifest)
        endpoints = [] if args.mode == "verify" and args.action == "delete" else load_endpoints(args.endpoints)
        if args.mode == "map":
            report = verification_map(objs, endpoints)
        else:
            with tempfile.TemporaryDirectory() as directory:
                cluster = Cluster(directory, time.monotonic() + args.timeout)
                report = verify(objs, endpoints, args.action, cluster, args.timeout, args.interval)
        print(json.dumps(report, indent=2))
        return int(report.get("outcome") == "failed")
    except (VerificationError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"outcome": "failed", "error": str(exc)}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
