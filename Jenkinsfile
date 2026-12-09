pipeline {
    agent any

    options {
        skipDefaultCheckout()
        disableConcurrentBuilds()
        timeout(time: 15, unit: 'MINUTES')
    }

    parameters {
        string(name: 'REPOSITORIO_LOCAL', defaultValue: '',
               description: 'Ruta de una copia local de Git. Vacío usa el repositorio configurado en Jenkins.')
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
    }

    post {
        always {
            junit testResults: 'reportes/pytest.xml', allowEmptyResults: true
            archiveArtifacts artifacts: 'dist/*.whl,dist/*.tar.gz,reportes/**', allowEmptyArchive: true
        }
    }
}
