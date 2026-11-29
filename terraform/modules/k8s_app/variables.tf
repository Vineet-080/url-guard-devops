variable "namespace" { type = string }
variable "replicas" { type = number }
variable "image" { type = string }
variable "secret_key" {
  type      = string
  sensitive = true
}
variable "node_port" { type = number }
