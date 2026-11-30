mock_provider "google" {}

# Make the computed values available to downstream resources at plan time.
override_resource {
  target          = module.networking.google_compute_network.vpc
  override_during = plan
  values = {
    id = "projects/wiring-test-project/global/networks/wiring-vpc"
  }
}

override_resource {
  target          = module.networking.google_compute_subnetwork.subnet
  override_during = plan
  values = {
    id = "projects/wiring-test-project/regions/europe-west1/subnetworks/wiring-vpc-subnet"
  }
}

override_resource {
  target          = module.iam.google_service_account.gke_sa
  override_during = plan
  values = {
    email = "gke-wiring-sa@wiring-test-project.iam.gserviceaccount.com"
  }
}

run "single_project_non_default_region" {
  command = plan

  variables {
    project_id  = "wiring-test-project"
    region      = "europe-west1"
    environment = "wiring"
    vpc_name    = "wiring-vpc"
  }

  assert {
    condition     = module.gke.cluster_name == "nexus-${var.environment}-gke-cluster"
    error_message = "GKE must derive the cluster name from the root environment input."
  }
}
