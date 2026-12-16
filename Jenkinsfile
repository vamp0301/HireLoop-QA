// Declarative pipeline mirroring .github/workflows/ci.yml for teams on Jenkins.
pipeline {
    agent { docker { image 'mcr.microsoft.com/playwright/python:v1.55.0-noble' } }

    options { timeout(time: 30, unit: 'MINUTES') }

    stages {
        stage('Install') {
            steps { sh 'pip install -r requirements.txt' }
        }
        stage('Smoke') {
            steps { sh 'pytest -m smoke -n auto --junitxml=reports/smoke.xml' }
        }
        stage('Regression') {
            parallel {
                stage('API + DB') {
                    steps { sh 'pytest tests/unit tests/api tests/db -n auto --junitxml=reports/api.xml' }
                }
                stage('UI') {
                    steps {
                        sh '''pytest tests/ui -n 2 --junitxml=reports/ui.xml \
                              --screenshot only-on-failure --tracing retain-on-failure --output reports/artifacts'''
                    }
                }
            }
        }
        stage('Fault injection') {
            steps { sh 'python scripts/fault_check.py' }
        }
    }

    post {
        always {
            junit 'reports/*.xml'
            archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
        }
    }
}
