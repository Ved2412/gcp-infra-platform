# 1. Create the Private GKE Cluster
resource "google_container_cluster" "primary" {
  name             = "nexus-${var.env}-gke-cluster"
  project          = var.project_id
  location         = var.region
  network          = var.network_id
  subnetwork        = var.subnetwork_id
  
  # We set initial_node_count to 1, but manage nodes via node_pool below
  remove_default_node_pool = true
  initial_node_count       = 1

  # Security: Make it a Private Cluster (Nodes have no public IPs)
  private_cluster_config {
    enable_private_nodes = true
    enable_private_endpoint = false # Master endpoint is public but restricted (for dev)
    master_ipv4_cidr_block  = "172.16.0.0/28"
  }

  # Security: Enable Workload Identity
  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }

  # Security: Allow only our specific network/IPs to access the cluster API
  master_authorized_networks_config {
    cidr_blocks {
      cidr_block = "0.0.0.0/0" # For dev, we allow access from anywhere. In prod, this would be the corporate VPN IP.
    }
  }

  # Use IP aliasing for advanced routing
  ip_allocation_policy {
    cluster_ipv4_cidr_block  = "/16"
    services_ipv4_cidr_block = "/22"
  }
}

# 2. Create a dedicated Node Pool
resource "google_container_node_pool" "primary_nodes" {
  name       = "nexus-${var.env}-node-pool"
  project    = var.project_id
  location   = var.region
  cluster    = google_container_cluster.primary.name
  node_count = 1 # Start small for dev environment

  node_config {
    machine_type = "e2-small" # Cost-effective for dev
    disk_size_gb = 30
    
    # Use the least-privilege SA we created in the IAM module
    service_account = var.gke_service_account_email
    
    # Required for Workload Identity
    oauth_scopes = [
      "https://www.googleapis.com/auth/cloud-platform"
    ]
  }
}