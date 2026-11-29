variable "kubeconfig_path" {
  description = "Path to kubeconfig file (e.g., ~/.kube/config)"
  type        = string
  default     = "~/.kube/config"
}

variable "namespace" {
  description = "Kubernetes namespace for URL Guard"
  type        = string
  default     = "url-guard"
}

variable "replicas" {
  description = "Number of API pod replicas"
  type        = number
  default     = 2
}

variable "container_image" {
  description = "Container image for URL Guard API"
  type        = string
  default     = "your-dockerhub-user/url-guard-api:latest"
}

variable "secret_key" {
  description = "Application signing secret"
  type        = string
  sensitive   = true
  default     = "change-me-in-production"
}

variable "node_port" {
  description = "NodePort exposed for URL Guard service"
  type        = number
  default     = 30080
}
