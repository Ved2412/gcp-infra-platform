# Replace the child modules so these runs exercise only the root input contract.
mock_provider "google" {}

override_module {
  target = module.networking
}

override_module {
  target = module.iam
}

override_module {
  target = module.gke
}

run "example" {
  command = plan
}

run "minimum_lengths" {
  command = plan

  variables {
    project_id  = "abc123"
    region      = "us-east1"
    environment = "d"
    vpc_name    = "n"
  }
}

run "maximum_lengths" {
  command = plan

  variables {
    project_id  = "pppppppppppppppppppppppppppppp"
    region      = "northamerica-northeast2"
    environment = "eeeeeeeeeeeeeeeeeeeeee"
    vpc_name    = "vvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv"
  }
}

run "project_too_short" {
  command = plan

  variables {
    project_id = "abc12"
  }

  expect_failures = [var.project_id]
}

run "project_too_long" {
  command = plan

  variables {
    project_id = "ppppppppppppppppppppppppppppppp"
  }

  expect_failures = [var.project_id]
}

run "project_bad_initial" {
  command = plan

  variables {
    project_id = "1dev-project"
  }

  expect_failures = [var.project_id]
}

run "project_bad_final" {
  command = plan

  variables {
    project_id = "dev-project-"
  }

  expect_failures = [var.project_id]
}

run "region_zone_suffix" {
  command = plan

  variables {
    region = "us-central1-a"
  }

  expect_failures = [var.region]
}

run "region_missing_number" {
  command = plan

  variables {
    region = "us-central"
  }

  expect_failures = [var.region]
}

run "region_uppercase" {
  command = plan

  variables {
    region = "US-central1"
  }

  expect_failures = [var.region]
}

run "environment_too_long" {
  command = plan

  variables {
    environment = "eeeeeeeeeeeeeeeeeeeeeee"
  }

  expect_failures = [var.environment]
}

run "environment_bad_character" {
  command = plan

  variables {
    environment = "dev_test"
  }

  expect_failures = [var.environment]
}

run "environment_empty" {
  command = plan

  variables {
    environment = ""
  }

  expect_failures = [var.environment]
}

run "vpc_too_long" {
  command = plan

  variables {
    vpc_name = "vvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv"
  }

  expect_failures = [var.vpc_name]
}

run "vpc_bad_initial" {
  command = plan

  variables {
    vpc_name = "2dev-vpc"
  }

  expect_failures = [var.vpc_name]
}

run "vpc_bad_final" {
  command = plan

  variables {
    vpc_name = "dev-vpc-"
  }

  expect_failures = [var.vpc_name]
}
