terraform {
  required_version = ">= 1.5.0"
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.29"
    }
  }
}

provider "kubernetes" {
  config_path = var.kubeconfig_path
}

module "url_guard_app" {
  source         = "./modules/k8s_app"
  namespace      = var.namespace
  replicas       = var.replicas
  image          = var.container_image
  secret_key     = var.secret_key
  node_port      = var.node_port
}
