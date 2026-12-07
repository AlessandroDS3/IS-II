# Resultados de aceptación

Ejecución local del 7 de diciembre de 2026 en Windows, con Flask, MySQL 8, Newman 6.2.3 y Chrome en modo headless.

## Primera ejecución

Antes de registrar los controladores REST, las seis peticiones iniciales de la colección de Identidad recibieron HTTP 404. Newman registró doce fallos al comprobar los estados y al intentar leer JSON de esas respuestas HTML. También fallaron los seis casos iniciales de pytest que esperaban HTTP 401 para una solicitud sin token, uno por módulo.

## Verificación del contrato

| Colección | Solicitudes | Aserciones | Fallos |
|---|---:|---:|---:|
| Identidad y acceso | 10 | 18 | 0 |
| Organización académica | 16 | 27 | 0 |
| Banco de preguntas | 16 | 29 | 0 |
| Diseño de evaluaciones | 14 | 24 | 0 |
| Evaluación | 25 | 44 | 0 |
| Publicación y ranking | 16 | 31 | 0 |
| **Total** | **97** | **173** | **0** |

Las solicitudes ejercitan las 64 operaciones del contrato. Se verificaron, entre otros comportamientos, el bloqueo de una cuenta desactivada con un JWT ya emitido, la aprobación de una pregunta con imagen, la importación de una clave CSV, la deduplicación de una cartilla y la publicación de un resultado de 100 puntos que su estudiante pudo consultar.

La prueba de importación procesa con OpenCV la plantilla del repositorio. Para reproducir la corrección y calificación de una marca conocida, el entorno prepara por separado una lectura de una pregunta con respuesta A. Cada ejecución usa un esquema y un directorio de archivos temporales propios.

## Verificación desde el navegador

Las 11 pruebas de acceso del laboratorio previo pasaron contra el nuevo portal. Se recuperó el archivo de pruebas de la rama `Identidad_Acceso` y se actualizaron en su servidor de prueba las importaciones de los servicios que cambió el monolito modular. Se comprobaron el formulario, las credenciales, la cuenta inactiva, los campos obligatorios, la selección de perfil, el cierre de sesión y las restricciones de los paneles.

El recorrido adicional de Selenium con MySQL verificó los seis módulos del coordinador, el registro y la búsqueda de un estudiante, la recarga de la pestaña, el cierre de sesión y los paneles de docente, estudiante y director. La suite de regresión de pytest completó **134 pruebas**.

[Casos BDD](ESCENARIOS.md) · [Instrucciones para reproducir las pruebas](../README.md#pruebas-de-aceptación-del-laboratorio)
