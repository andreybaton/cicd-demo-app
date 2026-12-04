pipeline {
    agent any

    parameters {
        string(name: 'REPO_URL', defaultValue: 'https://github.com', description: 'URL собственного Fork')
        string(name: 'GIT_BRANCH', defaultValue: 'master', description: 'Ветка для Checkout')
        booleanParam(name: 'RUN_TESTS', defaultValue: true, description: 'Запускать ли тесты')
        booleanParam(name: 'DEPLOY', defaultValue: false, description: 'Разрешать ли локальный деплой')
        string(name: 'APP_PORT', defaultValue: '18080', description: 'Порт хоста для приложения (1024-65535)')
    }

    stages {
        stage('Checkout') {
            steps {
                script {
                    if (!params.REPO_URL?.trim() || !params.GIT_BRANCH?.trim()) {
                        error("Ошибка Checkout: параметры REPO_URL и GIT_BRANCH не должны быть пустыми.")
                    }
                }
                checkout([
                    $class: 'GitSCM',
                    branches: [[name: "*/${params.GIT_BRANCH.trim()}"]],
                    userRemoteConfigs: [[url: params.REPO_URL.trim()]]
                ])
                script {
                    env.FULL_SHA = sh(script: 'git rev-parse HEAD', returnStdout: true).trim()
                    env.SHORT_SHA = sh(script: 'git rev-parse --short=7 HEAD', returnStdout: true).trim()
                    env.IMAGE_TAG = "student-app:${env.BUILD_NUMBER}-${env.SHORT_SHA}"
                }
                echo "=== Checkout успешно выполнен ==="
                echo "Ветка: ${params.GIT_BRANCH}"
                echo "Полный SHA коммита: ${env.FULL_SHA}"
                echo "BUILD_NUMBER: ${env.BUILD_NUMBER}"
            }
        }

        stage('Validate') {
            steps {
                script {
                    if (params.DEPLOY && !params.RUN_TESTS) {
                        error("Ошибка Validate: деплой запрещён при отключённых тестах (DEPLOY=true и RUN_TESTS=false).")
                    }
                    def portStr = params.APP_PORT?.trim() ?: ""
                    if (!(portStr ==~ /^\d+$/)) {
                        error("Ошибка Validate: APP_PORT должен быть целым числом (получено: '${portStr}').")
                    }
                    int portNum = portStr.toInteger()
                    if (portNum < 1024 || portNum > 65535) {
                        error("Ошибка Validate: APP_PORT должен быть в диапазоне 1024-65535 (получено: ${portNum}).")
                    }
                }
                sh '''
                    test -f README.md || { echo "Ошибка Validate: отсутствует README.md"; exit 1; }
                    test -f requirements.txt || { echo "Ошибка Validate: отсутствует requirements.txt"; exit 1; }
                    test -f Dockerfile || { echo "Ошибка Validate: отсутствует Dockerfile"; exit 1; }
                    test -f ansible/deploy.yml || { echo "Ошибка Validate: отсутствует ansible/deploy.yml"; exit 1; }
                    test -d src || { echo "Ошибка Validate: отсутствует каталог src/"; exit 1; }
                    test -d tests || { echo "Ошибка Validate: отсутствует каталог tests/"; exit 1; }
                    echo "Валидация параметров и структуры проекта пройдена успешно."
                '''
            }
        }

        stage('Lint') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install --quiet -r requirements.txt flake8 coverage
                    flake8 src tests
                '''
            }
        }

        stage('Test') {
            when {
                expression { return params.RUN_TESTS == true }
            }
            steps {
                sh '''
                    . .venv/bin/activate
                    rm -f coverage.xml .coverage
                    coverage run -m unittest discover -s tests -v
                    coverage report -m
                    coverage xml -o coverage.xml
                '''
            }
        }

        stage('Build Image') {
            steps {
                sh """
                    echo "Сборка Docker-образа: ${env.IMAGE_TAG}"
                    docker build -t "${env.IMAGE_TAG}" -t "student-app:latest" .

                    cat <<EOF > build-info.txt
Build Number: ${env.BUILD_NUMBER}
Git Branch: ${params.GIT_BRANCH}
Commit SHA: ${env.FULL_SHA}
Docker Image: ${env.IMAGE_TAG}
EOF
                """
                echo "Образ ${env.IMAGE_TAG} собран, build-info.txt сформирован."
            }
        }

        stage('Deploy') {
            when {
                expression { return params.DEPLOY == true }
            }
            steps {
                sh """
                    ansible-playbook ansible/deploy.yml \
                      -e "app_image=${env.IMAGE_TAG}" \
                      -e "app_port=${params.APP_PORT.trim()}"
                """
            }
        }

        stage('Verify') {
            when {
                expression { return params.DEPLOY == true }
            }
            steps {
                sh """
                    echo "Проверка доступности сервиса на http://127.0.0.1:${params.APP_PORT.trim()}/health"
                    curl --fail --silent --show-error "http://127.0.0.1:${params.APP_PORT.trim()}/health"
                    echo ""
                """
            }
        }
    }

    post {
        always {
            script {
                if (fileExists('build-info.txt')) {
                    archiveArtifacts artifacts: 'build-info.txt', allowEmptyArchive: true
                }
                if (fileExists('coverage.xml')) {
                    archiveArtifacts artifacts: 'coverage.xml', allowEmptyArchive: true
                }
            }
        }
        success {
            echo "ИТОГ: Сборка #${env.BUILD_NUMBER} завершилась УСПЕШНО (SUCCESS)."
        }
        failure {
            echo "ИТОГ: Сборка #${env.BUILD_NUMBER} завершилась С ОШИБКОЙ (FAILURE). Проверьте сообщение выше в Console Output."
        }
    }
}
