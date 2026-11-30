"""Run the offline Terraform tests and verify child resource values in the mocked plan."""

import json
from pathlib import Path
import subprocess


def check_wiring(plan):
    project = "wiring-test-project"
    region = "europe-west1"
    vpc = "wiring-vpc"
    network_id = f"projects/{project}/global/networks/{vpc}"
    subnet_id = f"projects/{project}/regions/{region}/subnetworks/{vpc}-subnet"
    account = "gke-wiring-sa"
    email = f"{account}@{project}.iam.gserviceaccount.com"
    cluster = "nexus-wiring-gke-cluster"
    node_pool = "module.gke.google_container_node_pool.primary_nodes"

    planned = {
        resource["address"]: resource["change"]["after"]
        for resource in plan["resource_changes"]
    }
    expected = {
        "module.networking.google_compute_network.vpc": {"name": vpc},
        "module.networking.google_compute_subnetwork.subnet": {
            "region": region, "network": network_id, "name": f"{vpc}-subnet",
        },
        "module.networking.google_compute_router.router": {
            "region": region, "network": network_id, "name": f"{vpc}-router",
        },
        "module.networking.google_compute_router_nat.nat": {
            "region": region, "router": f"{vpc}-router", "name": f"{vpc}-nat",
        },
        "module.iam.google_service_account.gke_sa": {"account_id": account, "email": email},
        "module.gke.google_container_cluster.primary": {
            "location": region, "network": network_id, "subnetwork": subnet_id, "name": cluster,
        },
        node_pool: {"location": region, "cluster": cluster, "name": "nexus-wiring-node-pool"},
    }
    for binding in ("log_writer", "metric_writer", "artifact_reader"):
        expected[f"module.iam.google_project_iam_member.gke_sa_{binding}"] = {
            "member": f"serviceAccount:{email}",
        }

    for address, attributes in expected.items():
        if address not in planned:
            raise SystemExit(f"Missing planned resource {address}")
        for attribute, value in {"project": project, **attributes}.items():
            actual = planned[address].get(attribute)
            if actual != value:
                raise SystemExit(f"{address}.{attribute}: expected {value!r}, got {actual!r}")

    node_accounts = [config.get("service_account") for config in planned[node_pool].get("node_config", [])]
    if node_accounts != [email]:
        raise SystemExit(f"{node_pool}: expected node service account {email!r}, got {node_accounts!r}")

    print(f"Wiring assertions passed for {len(expected)} planned resources.")


def main():
    root = Path(__file__).resolve().parent.parent
    result = subprocess.run(
        ["terraform", f"-chdir={root}", "test", "-json", "-verbose", "-var-file=terraform.tfvars.example"],
        stdout=subprocess.PIPE,
        text=True,
    )
    wiring_plan = None
    for line in result.stdout.splitlines():
        event = json.loads(line)
        if event["type"] == "test_plan":
            if event.get("@testfile") == "tests/wiring.tftest.hcl":
                wiring_plan = event["test_plan"]
            continue
        diagnostic = event.get("diagnostic", {})
        # Terraform also emits the expected validation errors from passing tests.
        if result.returncode == 0 and diagnostic.get("severity") == "error":
            continue
        print(event["@message"])
        if diagnostic.get("detail"):
            print(diagnostic["detail"])

    if result.returncode:
        raise SystemExit(result.returncode)
    if wiring_plan is None:
        raise SystemExit("Terraform did not emit the mocked wiring plan.")
    check_wiring(wiring_plan)


if __name__ == "__main__":
    main()
