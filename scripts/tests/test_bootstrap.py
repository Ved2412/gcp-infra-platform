import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[2]
PROJECT = "test-state-project"
PROJECT_NUMBER = "123456789012"
REGION = "us-central1"
BUCKET = "test-state-bucket"
PREFIX = "states/dev"
URI = f"gs://{BUCKET}"


def response(*args, stdout="", stderr="", code=0):
    return {"args": [*args, f"--project={PROJECT}", "--quiet"],
            "stdout": stdout, "stderr": stderr, "exit": code}


def bucket_metadata(**overrides):
    return {
        "name": BUCKET,
        "projectNumber": PROJECT_NUMBER,
        "location": REGION.upper(),
        "iamConfiguration": {
            "uniformBucketLevelAccess": {"enabled": True},
            "publicAccessPrevention": "enforced",
        },
        "versioning": {"enabled": True},
        **overrides,
    }


def list_buckets(stdout="[]", stderr="", code=0):
    return response("storage", "buckets", "list", "--raw", "--format=json", f"--filter=name={BUCKET}",
                    stdout=stdout, stderr=stderr, code=code)


def describe(metadata):
    return response("storage", "buckets", "describe", URI, "--raw", "--format=json", stdout=json.dumps(metadata))


def create(stderr="", code=0):
    return response("storage", "buckets", "create", URI, f"--location={REGION}",
                    "--uniform-bucket-level-access", "--public-access-prevention", stderr=stderr, code=code)


def update(stderr="", code=0):
    return response("storage", "buckets", "update", URI, "--versioning", stderr=stderr, code=code)


RESOLVE_PROJECT = response("projects", "describe", PROJECT, "--format=value(projectNumber)", stdout=PROJECT_NUMBER)
CREATION = (RESOLVE_PROJECT, list_buckets(), create(), describe(bucket_metadata(versioning={})),
            update(), describe(bucket_metadata()))


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="bootstrap-test-")
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.bin = self.directory / "bin"
        self.bin.mkdir()
        stub = self.bin / "gcloud"
        shutil.copyfile(ROOT / "scripts/tests/gcloud_stub.py", stub)
        stub.chmod(0o700)
        (self.bin / "python3").symlink_to(sys.executable)
        (self.bin / "dirname").symlink_to("/usr/bin/dirname")
        # Replace the inherited environment and PATH. Only the local stub resolves as gcloud.
        self.environment = {"PATH": str(self.bin), "BOOTSTRAP_STUB_DIR": str(self.directory), "PYTHONNOUSERSITE": "1"}
        self.assertEqual(shutil.which("gcloud", path=self.environment["PATH"]), str(stub))
        self.config = self.directory / "backend.hcl"
        self.config.write_text(f'bucket = "{BUCKET}"\nprefix = "{PREFIX}"\n')
        self.args = ["--project", PROJECT, "--region", REGION, "--backend-config", str(self.config)]
        self.expect()

    def expect(self, *responses):
        self.responses = responses
        (self.directory / "responses.json").write_text(json.dumps(responses))
        (self.directory / "calls.json").write_text("[]")

    def bootstrap(self, args=None):
        return subprocess.run(["/bin/bash", str(ROOT / "scripts/bootstrap.sh"), *(self.args if args is None else args)],
                              cwd=self.directory, env=self.environment, capture_output=True, text=True, timeout=10)

    def assert_calls(self):
        calls = json.loads((self.directory / "calls.json").read_text())
        self.assertEqual(calls, [item["args"] for item in self.responses])

    def assert_failure(self, result, message, code=1):
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertIn(message, result.stderr)
        self.assert_calls()

    def test_missing_required_arguments(self):
        for index in (0, 2, 4):
            with self.subTest(argument=self.args[index]):
                self.assert_failure(self.bootstrap(self.args[:index] + self.args[index + 2:]), self.args[index], code=2)

    def test_invalid_arguments(self):
        for index, value in ((1, "Invalid_Project"), (3, "us-central1-a"), (5, str(self.directory / "absent.hcl"))):
            with self.subTest(value=value):
                args = self.args.copy()
                args[index] = value
                self.assert_failure(self.bootstrap(args), "error:", code=2)

    def test_invalid_backend_config(self):
        for config in (
            'bucket = "missing-prefix"\n',
            'bucket = "dup-first"\nbucket = "dup-second"\nprefix = "states/dev"\n',
            'bucket = "UPPERCASE"\nprefix = "states/dev"\n',
            'bucket = "valid-bucket"\nprefix = "../dev"\n',
            'bucket = "valid-bucket"\nprefix = "${var.env}"\n',
            'bucket = "valid-bucket"\nprefix = "states/dev"\nproject = "state-project"\n',
        ):
            with self.subTest(config=config):
                self.config.write_text(config)
                self.assert_failure(self.bootstrap(), str(self.config), code=2)

    def test_backend_file_is_never_executed(self):
        marker = self.directory / "executed"
        self.config.write_text(f'bucket = "$(echo executed > {marker})"\nprefix = "states/dev"\n')
        self.assert_failure(self.bootstrap(), "bucket must use", code=2)
        self.assertFalse(marker.exists())

    def test_dry_run_does_not_resolve_or_invoke_gcloud(self):
        (self.bin / "gcloud").unlink()
        result = self.bootstrap([*self.args, "--dry-run"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"State: {URI}/{PREFIX}", result.stdout)
        self.assertIn("Dry run", result.stdout)
        self.assert_calls()

    def test_backend_example_is_shared_with_terraform(self):
        dev = ROOT / "environments/dev"
        example = dev / "backend.hcl.example"
        assignments = dict(line.split("=", 1) for line in example.read_text().splitlines() if "=" in line)
        settings = {key.strip(): json.loads(value) for key, value in assignments.items()}
        self.assertEqual(set(settings), {"bucket", "prefix"})
        self.assertEqual("".join((dev / "backend.tf").read_text().split()), 'terraform{backend"gcs"{}}')
        result = self.bootstrap([*self.args[:-1], str(example), "--dry-run"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"gs://{settings['bucket']}/{settings['prefix']}", result.stdout)
        self.assert_calls()

    def test_bucket_not_found_creates_and_verifies(self):
        self.expect(*CREATION)
        result = self.bootstrap()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"{URI} was not found in project {PROJECT}", result.stdout)
        self.assertIn(f"Created and verified bucket {URI}", result.stdout)
        self.assert_calls()

    def test_permission_denied_stops(self):
        self.expect(RESOLVE_PROJECT, list_buckets(stderr="403 Permission denied", code=1))
        self.assert_failure(self.bootstrap(), "List state buckets: gcloud exited 1: 403 Permission denied")

    def test_authentication_failure_stops(self):
        self.expect({**RESOLVE_PROJECT, "stdout": "", "stderr": "401 Authentication required", "exit": 1})
        self.assert_failure(self.bootstrap(), "Resolve backend project: gcloud exited 1: 401 Authentication required")

    def test_connectivity_failure_stops(self):
        self.expect(RESOLVE_PROJECT, list_buckets(stderr="Could not resolve storage.googleapis.com", code=1))
        self.assert_failure(self.bootstrap(), "Could not resolve storage.googleapis.com")

    def test_malformed_bucket_list_stops(self):
        for stdout in ("not JSON", "{}", '[{"projectNumber":"123"}]'):
            with self.subTest(stdout=stdout):
                self.expect(RESOLVE_PROJECT, list_buckets(stdout))
                self.assert_failure(self.bootstrap(), "List state buckets")

    def test_existing_bucket_is_reused_without_mutation(self):
        self.expect(RESOLVE_PROJECT, list_buckets(json.dumps([bucket_metadata()])))
        result = self.bootstrap()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"Verified existing bucket {URI}", result.stdout)
        self.assert_calls()

    def test_wrong_or_unknown_bucket_owner_is_rejected(self):
        for number in ("222222222222", None):
            with self.subTest(project_number=number):
                self.expect(RESOLVE_PROJECT, list_buckets(json.dumps([bucket_metadata(projectNumber=number)])))
                self.assert_failure(self.bootstrap(), "owning project number does not match")

    def test_incompatible_bucket_controls_are_rejected(self):
        baseline_iam = bucket_metadata()["iamConfiguration"]
        for settings, message in (
            ({"location": "EUROPE-WEST1"}, "bucket location does not match"),
            ({"iamConfiguration": {**baseline_iam, "uniformBucketLevelAccess": {"enabled": False}}}, "uniform bucket-level access"),
            ({"iamConfiguration": {**baseline_iam, "publicAccessPrevention": "inherited"}}, "public access prevention"),
            ({"versioning": {}}, "object versioning is disabled"),
            ({"retentionPolicy": {"retentionPeriod": "3600"}}, "retention policy can block lock deletion"),
            ({"defaultEventBasedHold": True}, "default event-based holds can block lock deletion"),
        ):
            with self.subTest(settings=settings):
                metadata = bucket_metadata(**settings)
                self.expect(RESOLVE_PROJECT, list_buckets(json.dumps([metadata])))
                self.assert_failure(self.bootstrap(), message)

    def test_creation_failure_and_global_name_conflict_stop(self):
        for message in ("503 Service unavailable", "409 Bucket already exists"):
            with self.subTest(message=message):
                self.expect(RESOLVE_PROJECT, list_buckets(), create(stderr=message, code=1))
                self.assert_failure(self.bootstrap(), f"Create state bucket: gcloud exited 1: {message}")

    def test_creation_with_unverified_owner_does_not_update(self):
        self.expect(RESOLVE_PROJECT, list_buckets(), create(), describe(bucket_metadata(projectNumber="222222222222")))
        self.assert_failure(self.bootstrap(), "owning project number does not match")

    def test_failed_versioning_leaves_bucket_for_explicit_review(self):
        self.expect(*CREATION[:4], update(stderr="403 Permission denied", code=1),
                    RESOLVE_PROJECT, list_buckets(json.dumps([bucket_metadata(versioning={})])))
        first = self.bootstrap()
        self.assertEqual(first.returncode, 1, first.stdout + first.stderr)
        self.assertIn("was created and may be incomplete", first.stderr)
        self.assert_failure(self.bootstrap(), "object versioning is disabled")

    def test_idempotent_rerun_only_reads(self):
        self.expect(*CREATION, RESOLVE_PROJECT, list_buckets(json.dumps([bucket_metadata()])))
        first = self.bootstrap()
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.bootstrap()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn(f"Verified existing bucket {URI}", second.stdout)
        self.assert_calls()
