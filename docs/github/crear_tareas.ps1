<#
Crea en GitHub las etiquetas, los issues y el tablero Kanban de la Práctica 08 a partir de tareas.csv.

Requisitos: GitHub CLI autenticado con permisos de proyecto:
    gh auth login
    gh auth refresh -s project

Uso (desde la raíz del repositorio):
    .\docs\github\crear_tareas.ps1 -Propietario AlessandroDS3 -Repositorio AlessandroDS3/IS-II
    .\docs\github\crear_tareas.ps1 ... -Semana 1      # solo las tareas de una semana
    .\docs\github\crear_tareas.ps1 ... -Simular       # muestra lo que haría sin crear nada

Las columnas del tablero (TO-DO, CURRENT ITERATION, IN PROGRESS, FIX VALIDATION, DONE) se configuran en el
campo "Status" del proyecto desde la web (Settings -> Status), porque la CLI no edita las opciones de ese campo.
#>
param(
    [Parameter(Mandatory = $true)][string]$Propietario,
    [Parameter(Mandatory = $true)][string]$Repositorio,
    [string]$Proyecto = 'Práctica 08 - Rediseño Monolito Modular',
    [int]$Semana = 0,
    [switch]$Simular
)
$ErrorActionPreference = 'Stop'
$tareas = Import-Csv -Path (Join-Path $PSScriptRoot 'tareas.csv')
if ($Semana -gt 0) { $tareas = $tareas | Where-Object { [int]$_.semana -eq $Semana } }

$etiquetas = @{
    'design smell' = 'd93f0b'; 'architectural smell' = 'b60205'; 'configuracion' = '0e8a16'
    'semana-1' = 'c5def5'; 'semana-2' = 'bfd4f2'; 'semana-3' = 'd4c5f9'
}
foreach ($nombre in $etiquetas.Keys) {
    if ($Simular) { Write-Host "[simular] etiqueta $nombre"; continue }
    gh label create $nombre --color $etiquetas[$nombre] --repo $Repositorio --force | Out-Null
}

$numeroProyecto = $null
if (-not $Simular) {
    $existente = gh project list --owner $Propietario --format json | ConvertFrom-Json
    $numeroProyecto = ($existente.projects | Where-Object { $_.title -eq $Proyecto } | Select-Object -First 1).number
    if (-not $numeroProyecto) {
        $numeroProyecto = (gh project create --owner $Propietario --title $Proyecto --format json | ConvertFrom-Json).number
    }
}

foreach ($t in $tareas) {
    $cuerpo = @"
**Descripción:** $($t.descripcion)

| Responsable | Prioridad | Duración estimada | Semana |
|---|---|---|---|
| $($t.responsable) | $($t.prioridad) | $($t.duracion) | $($t.semana) |

Cerrar con un commit cuyo mensaje incluya ``Fix #<número de este issue>``.
"@
    $titulo = "[S$($t.semana)] $($t.titulo)"
    if ($Simular) { Write-Host "[simular] issue: $titulo ($($t.etiqueta))"; continue }
    $url = gh issue create --repo $Repositorio --title $titulo --body $cuerpo --label $t.etiqueta --label "semana-$($t.semana)"
    gh project item-add $numeroProyecto --owner $Propietario --url $url | Out-Null
    Write-Host "Creado: $url"
}
