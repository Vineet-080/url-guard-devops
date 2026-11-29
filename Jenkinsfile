pipeline {
    agent any

    environment {
        IMAGE_NAME = "your-dockerhub-user/url-guard-api"
        IMAGE_TAG  = "${env.BUILD_NUMBER}"
        SONAR_PROJECT_KEY = "url-guard-devops"
        K8S_NAMESPACE = "url-guard"
    }

    triggers {
        githubPush()
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build & Install Dependencies') {
            steps {
                dir('backend') {
                    sh '''
                        python3 -m venv .venv
                        . .venv/bin/activate
                        pip install --upgrade pip
                        pip install -r requirements.txt
                    '''
                }
            }
        }

        stage('Automated Unit Tests') {
            steps {
                dir('backend') {
                    sh '''
                        . .venv/bin/activate
                        pytest test_backend.py --junitxml=test-results.xml -v
                    '''
                }
            }
            post {
                always {
                    junit 'backend/test-results.xml'
                }
            }
        }

        stage('SonarQube Code Analysis') {
            steps {
                withCredentials([string(credentialsId: 'sonarqube-token', variable: 'SONAR_TOKEN')]) {
                    sh '''
                        echo "Running SonarQube scan for ${SONAR_PROJECT_KEY}..."
                        if command -v sonar-scanner >/dev/null 2>&1; then
                            sonar-scanner -Dsonar.login=${SONAR_TOKEN}
                        else
                            echo "sonar-scanner CLI not installed on agent; skipping local execution."
                        fi
                    '''
                }
            }
        }

        stage('Docker Build & Package') {
            steps {
                dir('backend') {
                    sh "docker build -t ${IMAGE_NAME}:${IMAGE_TAG} -t ${IMAGE_NAME}:latest ."
                }
            }
        }

        stage('Container Security Scan') {
            steps {
                sh '''
                    if command -v trivy >/dev/null 2>&1; then
                        trivy image --exit-code 0 --severity HIGH,CRITICAL ${IMAGE_NAME}:${IMAGE_TAG}
                    else
                        echo "Trivy not installed on agent; skipping container CVE scan."
                    fi
                '''
            }
        }

        stage('Push Docker Image') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DOCKER_USER', passwordVariable: 'DOCKER_PASS')]) {
                    sh '''
                        echo "${DOCKER_PASS}" | docker login -u "${DOCKER_USER}" --password-stdin
                        docker push ${IMAGE_NAME}:${IMAGE_TAG}
                        docker push ${IMAGE_NAME}:latest
                    '''
                }
            }
        }

        stage('Deploy to Kubernetes') {
            steps {
                withCredentials([file(credentialsId: 'kubeconfig-file', variable: 'KUBECONFIG')]) {
                    sh '''
                        kubectl apply -f k8s/namespace.yaml
                        kubectl apply -f k8s/ -n ${K8S_NAMESPACE}
                        kubectl set image deployment/url-guard-api url-guard-api=${IMAGE_NAME}:${IMAGE_TAG} -n ${K8S_NAMESPACE}
                        kubectl rollout status deployment/url-guard-api -n ${K8S_NAMESPACE}
                    '''
                }
            }
        }
    }

    post {
        success {
            echo "Pipeline succeeded for build ${env.BUILD_NUMBER}."
        }
        failure {
            echo "Pipeline failed for build ${env.BUILD_NUMBER}. Check logs and JUnit report."
        }
    }
}
