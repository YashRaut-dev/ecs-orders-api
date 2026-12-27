terraform {
  required_version = ">= 1.11"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
  }
  backend "s3" {
    key          = "app/terraform.tfstate"
    region       = "ap-south-1"
    use_lockfile = true
    encrypt      = true
  }
}

provider "aws" {
  region = "ap-south-1"
}

data "aws_availability_zones" "available" { state = "available" }
data "aws_ecr_repository" "app" { name = "orders-api" }
data "aws_iam_role" "execution" { name = "orders-execution" }
