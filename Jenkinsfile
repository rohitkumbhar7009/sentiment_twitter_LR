pipeline {
    agent any
    stages {
        stage('Build Docker Image') {
            steps {
                node {
                    sh 'docker build -t your-image-name:latest .'
                }
            }
        }
        stage('Push Docker Image') {
            steps {
                node {
                    withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'rohitkumbhar7009

', passwordVariable: 'Gulmatr@7009')]) {
                        sh 'echo $DOCKER_PASS | docker login -u $DOCKER_USER --password-stdin'
                        sh 'docker push your-image-name:latest'
                    }
                }
            }
        }
    }
}
