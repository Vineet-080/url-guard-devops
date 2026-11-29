resource "kubernetes_namespace" "this" {
  metadata {
    name = var.namespace
  }
}

resource "kubernetes_secret" "this" {
  metadata {
    name      = "url-guard-secret"
    namespace = kubernetes_namespace.this.metadata[0].name
  }
  data = {
    URL_GUARD_SECRET_KEY = var.secret_key
  }
}

resource "kubernetes_deployment" "this" {
  metadata {
    name      = "url-guard-api"
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = { app = "url-guard-api" }
  }
  spec {
    replicas = var.replicas
    selector {
      match_labels = { app = "url-guard-api" }
    }
    template {
      metadata {
        labels = { app = "url-guard-api" }
      }
      spec {
        container {
          name  = "url-guard-api"
          image = var.image
          image_pull_policy = "IfNotPresent"
          port {
            container_port = 8000
          }
          env {
            name = "URL_GUARD_SECRET_KEY"
            value_from {
              secret_key_ref {
                name = kubernetes_secret.this.metadata[0].name
                key  = "URL_GUARD_SECRET_KEY"
              }
            }
          }
        }
      }
    }
  }
}

resource "kubernetes_service" "this" {
  metadata {
    name      = "url-guard-service"
    namespace = kubernetes_namespace.this.metadata[0].name
  }
  spec {
    type = "NodePort"
    selector = {
      app = "url-guard-api"
    }
    port {
      port        = 8000
      target_port = 8000
      node_port   = var.node_port
    }
  }
}
