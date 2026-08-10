# 1. Create the Custom VPC
resource "google_compute_network" "vpc" {
  name                            = var.vpc_name
  project                         = var.project_id
  auto_create_subnetworks         = false # We want to manually control subnets
  routing_mode                    = "REGIONAL"
  delete_default_routes_on_create = true   # Security: Removes default internet gateway route
}

# 2. Create a Private Subnet in the VPC
resource "google_compute_subnetwork" "subnet" {
  name                     = "${var.vpc_name}-subnet"
  project                  = var.project_id
  region                   = var.region
  ip_cidr_range            = "10.10.0.0/24"
  network                  = google_compute_network.vpc.id
  private_ip_google_access = true # Allows resources without public IPs to reach Google APIs
}

# 3. Create a Cloud Router (Required for Cloud NAT)
resource "google_compute_router" "router" {
  name    = "${var.vpc_name}-router"
  project = var.project_id
  region  = var.region
  network = google_compute_network.vpc.id
}

# 4. Create Cloud NAT (Allows private resources to reach the internet egress)
resource "google_compute_router_nat" "nat" {
  name                               = "${var.vpc_name}-nat"
  project                            = var.project_id
  region                             = var.region
  router                             = google_compute_router.router.name
  nat_ip_allocate_option             = "AUTO_ONLY"
  source_subnetwork_ip_ranges_to_nat = "ALL_SUBNETWORKS_ALL_IP_RANGES"
}