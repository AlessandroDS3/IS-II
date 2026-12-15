pipeline {
    agent any

    options {
        skipDefaultCheckout()
        disableConcurrentBuilds()
        timeout(time: 40, unit: 'MINUTES')
    }

    parameters {
        string(name: 'REPOSITORIO_LOCAL', defaultValue: '',
               description: 'Ruta de una copia local de Git. Vacío usa el repositorio configurado en Jenkins.')
    }

    triggers {
        pollSCM('* * * * *')
    }

    environment {
        POETRY_VIRTUALENVS_IN_PROJECT = 'true'
        PYTHONUTF8 = '1'
    }

    stages {
        stage('Código fuente') {
            steps {
                deleteDir()
                script {
                    if (params.REPOSITORIO_LOCAL?.trim()) {
                        withEnv(["REPOSITORIO_LOCAL=${params.REPOSITORIO_LOCAL.trim()}", 'GIT_CONFIG_COUNT=0']) {
                            powershell '''
                                $ErrorActionPreference = 'Stop'
                                $repo = (Resolve-Path -LiteralPath $env:REPOSITORIO_LOCAL).Path
                                $fuentes = Join-Path $env:WORKSPACE 'fuentes.tar'
                                git -C $repo log -1 --format='%h %s'
                                if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
                                git -C $repo archive --format=tar "--output=$fuentes" HEAD
                                if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
                                tar.exe -xf $fuentes -C $env:WORKSPACE
                                if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
                                Remove-Item -LiteralPath $fuentes
                            '''
                        }
                    } else {
                        checkout scm
                    }
                }
            }
        }

        stage('Dependencias') {
            steps {
                bat 'py -3.13 -m venv .herramientas-ci'
                bat '.herramientas-ci\\Scripts\\python.exe -m pip install poetry==2.4.3'
                bat '.herramientas-ci\\Scripts\\poetry.exe check --lock'
                bat '.herramientas-ci\\Scripts\\poetry.exe env use "%WORKSPACE%\\.herramientas-ci\\Scripts\\python.exe"'
                bat '.herramientas-ci\\Scripts\\poetry.exe install --with test --no-interaction --no-ansi'
            }
        }

        stage('Pruebas y cobertura') {
            steps {
                bat '.venv\\Scripts\\python.exe -m pytest --junitxml=reportes/pytest.xml --cov=Sistema_Academico --cov-report=xml:reportes/cobertura.xml --cov-report=html:reportes/cobertura'
            }
        }

        stage('Construcción') {
            steps {
                bat '.herramientas-ci\\Scripts\\poetry.exe build --no-interaction --no-ansi'
            }
        }

        stage('Pruebas de aceptación') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'sistema-academico-mysql-ci',
                                                  usernameVariable: 'SISTEMA_MYSQL_USER',
                                                  passwordVariable: 'SISTEMA_MYSQL_PASSWORD')]) {
                    bat '.venv\\Scripts\\python.exe Sistema_Academico\\aceptacion\\ejecutar.py --reportes reportes\\aceptacion'
                }
            }
        }

        stage('SonarQube') {
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    withCredentials([string(credentialsId: 'sistema-academico-sonar-ci', variable: 'SONAR_TOKEN')]) {
                        bat 'sonar-scanner.bat'
                    }
                }
            }
        }

        stage('Rendimiento con JMeter') {
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    withCredentials([usernamePassword(credentialsId: 'sistema-academico-mysql-ci',
                                                      usernameVariable: 'SISTEMA_MYSQL_USER',
                                                      passwordVariable: 'SISTEMA_MYSQL_PASSWORD')]) {
                        bat '.venv\\Scripts\\python.exe Sistema_Academico\\aceptacion\\ejecutar.py --solo rendimiento --reportes reportes'
                    }
                }
            }
        }

        stage('Seguridad pasiva con ZAP') {
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    withCredentials([usernamePassword(credentialsId: 'sistema-academico-mysql-ci',
                                                      usernameVariable: 'SISTEMA_MYSQL_USER',
                                                      passwordVariable: 'SISTEMA_MYSQL_PASSWORD')]) {
                        bat '.venv\\Scripts\\python.exe Sistema_Academico\\aceptacion\\ejecutar.py --solo seguridad --reportes reportes'
                    }
                }
            }
        }

        stage('Despliegue con Docker') {
            // SonarQube, JMeter y ZAP dejan continuar el pipeline si fallan: aquí se exige que todo haya pasado.
            when { expression { currentBuild.currentResult == 'SUCCESS' } }
            environment {
                SISTEMA_VERSION = "${env.BUILD_NUMBER}"
            }
            steps {
                withCredentials([string(credentialsId: 'sistema-academico-mysql-despliegue', variable: 'SISTEMA_MYSQL_PASSWORD'),
                                 string(credentialsId: 'sistema-academico-secret-key', variable: 'SISTEMA_SECRET_KEY')]) {
                    // Un corte de red al descargar dependencias no debe perder todo el build.
                    retry(2) {
                        bat 'docker compose build'
                    }
                    bat 'docker compose up -d --wait --wait-timeout 300'
                    bat 'docker compose ps'
                }
            }
        }
    }

    post {
        always {
            junit testResults: 'reportes/pytest.xml,reportes/aceptacion/*.xml', allowEmptyResults: true
            archiveArtifacts artifacts: 'dist/*.whl,dist/*.tar.gz,reportes/**,.scannerwork/report-task.txt',
                             allowEmptyArchive: true
            script {
                if (env.CORREO_EQUIPO?.trim()) {
                    // Un fallo del servidor de correo no cambia el resultado del build.
                    catchError(buildResult: 'SUCCESS', stageResult: 'UNSTABLE') {
                        mail to: env.CORREO_EQUIPO.trim(),
                             subject: "${currentBuild.currentResult}: ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                             body: "Resultado: ${currentBuild.currentResult}\nDetalle e informes: ${env.BUILD_URL}"
                    }
                }
            }
        }
    }
}
