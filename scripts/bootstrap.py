"""Create or verify the state bucket from the same file passed to Terraform init."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys


class BootstrapError(Exception):
    """A bootstrap step could not be completed safely."""


def read_backend(path):
    settings = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith(("#", "//")):
            continue
        match = re.fullmatch(r'(bucket|prefix)\s*=\s*"([^"\\]*)"', line)
        if not match:
            raise ValueError(f"{path}:{line_number}: expected a literal bucket or prefix assignment")
        key, value = match.groups()
        if key in settings:
            raise ValueError(f"{path}:{line_number}: duplicate {key} assignment")
        settings[key] = value

    if settings.keys() != {"bucket", "prefix"}:
        raise ValueError(f"{path}: both bucket and prefix are required")

    bucket = settings["bucket"]
    if (not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", bucket)
            or bucket.startswith("goog") or "google" in bucket):
        raise ValueError(f"{path}: bucket must use a 3–63 character lowercase DNS-style name")

    prefix = settings["prefix"]
    segment = r"[A-Za-z0-9_][A-Za-z0-9_.-]*"
    if not re.fullmatch(rf"{segment}(/{segment})*", prefix):
        raise ValueError(f"{path}: prefix must be a nonempty slash-separated relative path")
    return bucket, prefix


def gcloud(project, action, *args):
    try:
        result = subprocess.run(
            ["gcloud", *args, f"--project={project}", "--quiet"],
            capture_output=True,
            text=True,
            timeout=120,
        )
    except OSError as error:
        raise BootstrapError(f"{action}: cannot run gcloud: {error}") from error
    except subprocess.TimeoutExpired as error:
        raise BootstrapError(f"{action}: gcloud timed out") from error
    if result.returncode:
        reason = result.stderr.strip() or result.stdout.strip() or "no error details"
        raise BootstrapError(f"{action}: gcloud exited {result.returncode}: {reason}")
    return result.stdout.strip()


def read_json(output, action):
    try:
        return json.loads(output)
    except ValueError as error:
        raise BootstrapError(f"{action}: gcloud returned invalid JSON") from error


def setting(bucket, *keys):
    for key in keys:
        if not isinstance(bucket, dict):
            return None
        bucket = bucket.get(key)
    return bucket


def verify_bucket(metadata, bucket, project_number, region, *, require_versioning=True):
    if setting(metadata, "name") != bucket or str(setting(metadata, "projectNumber")) != project_number:
        raise BootstrapError(f"gs://{bucket}: bucket identity or owning project number does not match")
    if str(setting(metadata, "location")).lower() != region:
        raise BootstrapError(f"gs://{bucket}: bucket location does not match {region}")

    checks = {
        "uniform bucket-level access is disabled":
            setting(metadata, "iamConfiguration", "uniformBucketLevelAccess", "enabled") is not True,
        "public access prevention is not enforced":
            setting(metadata, "iamConfiguration", "publicAccessPrevention") != "enforced",
        "object versioning is disabled": require_versioning and setting(metadata, "versioning", "enabled") is not True,
        "bucket retention policy can block lock deletion": bool(setting(metadata, "retentionPolicy")),
        "default event-based holds can block lock deletion": setting(metadata, "defaultEventBasedHold") is True,
    }
    for reason, incompatible in checks.items():
        if incompatible:
            raise BootstrapError(f"gs://{bucket}: {reason}; review the bucket before reuse")


def bootstrap(project, region, bucket):
    uri = f"gs://{bucket}"
    project_number = gcloud(project, "Resolve backend project", "projects", "describe", project,
                            "--format=value(projectNumber)")
    if not re.fullmatch(r"[0-9]+", project_number):
        raise BootstrapError("Resolve backend project: gcloud did not return a project number")

    # A successful project-scoped listing can establish absence without parsing error text.
    action = "List state buckets"
    candidates = read_json(gcloud(project, action, "storage", "buckets", "list", "--raw", "--format=json",
                                  f"--filter=name={bucket}"), action)
    if not isinstance(candidates, list) or any(not isinstance(setting(item, "name"), str) for item in candidates):
        raise BootstrapError(f"{action}: gcloud did not return a bucket list")
    for metadata in candidates:
        if metadata["name"] == bucket:
            verify_bucket(metadata, bucket, project_number, region)
            print(f"Verified existing bucket {uri}.")
            return

    print(f"{uri} was not found in project {project}; creating it.", flush=True)
    gcloud(project, "Create state bucket", "storage", "buckets", "create", uri, f"--location={region}",
           "--uniform-bucket-level-access", "--public-access-prevention")

    # gcloud supports versioning on update. Restrict that update to a successful create.
    action = "Verify newly created state bucket"
    try:
        metadata = read_json(gcloud(project, action, "storage", "buckets", "describe", uri, "--raw", "--format=json"),
                             action)
        verify_bucket(metadata, bucket, project_number, region, require_versioning=False)
        if setting(metadata, "versioning", "enabled") is not True:
            gcloud(project, "Enable object versioning on new bucket", "storage", "buckets", "update", uri, "--versioning")
            metadata = read_json(gcloud(project, action, "storage", "buckets", "describe", uri, "--raw", "--format=json"),
                                 action)
            verify_bucket(metadata, bucket, project_number, region)
    except BootstrapError as error:
        raise BootstrapError(f"{error}\n{uri} was created and may be incomplete. Review it before using it for state.") from error
    print(f"Created and verified bucket {uri}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--project", required=True, help="Google Cloud project that owns the state bucket")
    parser.add_argument("--region", required=True, help="Single Google Cloud region for the state bucket")
    parser.add_argument("--backend-config", required=True, type=Path, help="Local backend.hcl passed to Terraform init")
    parser.add_argument("--dry-run", action="store_true", help="Print the target without invoking gcloud")
    args = parser.parse_args()

    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", args.project):
        parser.error("--project must be a valid Google Cloud project ID")
    if not re.fullmatch(r"[a-z]+-[a-z]+[0-9]+", args.region):
        parser.error("--region must be a Google Cloud region such as us-central1")
    try:
        bucket, prefix = read_backend(args.backend_config)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print(f"Backend project: {args.project}\nBucket region: {args.region}\nState: gs://{bucket}/{prefix}", flush=True)
    if args.dry_run:
        print("Dry run. No cloud operations performed.")
        return 0

    try:
        bootstrap(args.project, args.region, bucket)
    except BootstrapError as error:
        print(f"Bootstrap failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
