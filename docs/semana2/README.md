# Semana 2 (8/12): modularización física y pruebas de API

Actividades de la práctica cubiertas: **B.5** (separar los datos lógicamente y desacoplar la base de datos),
**B.7** (reejecución de pruebas con dobles de prueba) y **C.1** (capa API: pruebas de aceptación BDD con
Postman, controladores REST que devuelven JSON y ejecución de las colecciones como prueba funcional).

## 1. Modularización física: cada módulo es dueño de sus datos

### 1.1 Propiedad de tablas

Cada tabla, vista y procedimiento almacenado pertenece a **un único** contexto. El catálogo está en
[`herramientas/acoplamiento_datos.py`](../../herramientas/acoplamiento_datos.py) (`PROPIEDAD`) y lo verifica
`tests/test_datos_por_modulo.py`.

| Módulo | Tablas propias (resumen) |
|---|---|
| identidad_acceso | usuarios, roles, usuario_roles, permisos, paneles, coordinadores, directores |
| organizacion_academica | estudiantes, docentes, areas, ejes_tematicos, materias, docente_materias, ciclos_preparacion, grupos_academicos, historiales |
| banco_preguntas | preguntas, pregunta_versiones, alternativas_pregunta, temas, revisiones_pregunta, pregunta_areas, pregunta_imagenes |
| diseno_evaluaciones | simulacros, examenes, versiones_examen, distribucion_examen, examen_preguntas, revisiones_clave, plantilla_respuestas, configuracion_puntaje |
| evaluacion | participaciones, cartillas, procesamiento_cartilla, respuestas_detectadas, correcciones_manual, resultados_examen, detalle_resultado, resultado_materia, cargas_omr |
| publicacion_ranking | publicaciones_examen, publicacion_resultados, reportes, vistas `vw_ranking_*`, `vw_resultados_*`, `vw_estadisticas_*`, `sp_publicar_examen` |

### 1.2 Comunicación entre módulos sin JOIN: puertos de contrato y eventos

Cada módulo **publica puertos de consulta** en su `contrato.py` (interfaces `Protocol`). Los implementa en su
propia infraestructura **leyendo solo sus tablas**, y los demás módulos los reciben por inyección de
dependencias. `app.py` compone en dos fases: (1) `publicar_puertos`, (2) `construir_servicios`.

| Puerto (contrato) | Dueño | Consumidores | Reemplaza a |
|---|---|---|---|
| `IConsultaOrganizacion` (áreas, ciclos, nombres por id, cuenta vinculada a estudiante) | Organización | Identidad, Banco, Diseño | `JOIN areas`, `JOIN ciclos_preparacion`, `SELECT ... FROM estudiantes` en Identidad |
| `ICatalogoExamenes` | Diseño de Evaluaciones | Banco, Evaluación, Publicación | `RepositorioSQL.examenes()` del kernel (JOIN `examenes`–`areas`) y la consulta duplicada en el banco |
| `IPendientesBanco`, `IPendientesEvaluacion` | Banco, Evaluación | Panel del coordinador (Organización) | Una sola consulta de Organización sobre `preguntas`, `cartillas`, `respuestas_detectadas` y `resultados_examen` |
| Evento `RolesAsignados` (bus en `compartido/aplicacion/eventos.py`) | Identidad (emisor) | Organización (crea el perfil docente) | `INSERT INTO docentes` ejecutado por Identidad (escritura en tabla ajena) |

Ejemplo: Diseño ya no hace JOIN con `areas`. Lee sus exámenes y pide los nombres a Organización:

```python
filas = conexion.execute(SQL_EXAMENES)            # solo examenes + simulacros (tablas propias)
areas = self.organizacion.nombres_areas(f['id_area'] for f in filas)   # contrato de Organización
```

### 1.3 Conexión y usuario MySQL por módulo

- `app.motores_por_modulo`: cada módulo puede usar su propia conexión con
  `SISTEMA_DATABASE_URL_<MODULO>` (por ejemplo, `SISTEMA_DATABASE_URL_EVALUACION`). Así se puede mover un
  módulo a otro esquema u otro servidor sin tocar a los demás.
- [`migraciones/permisos_por_modulo.sql`](../../Sistema_Academico/migraciones/permisos_por_modulo.sql) (generado):
  crea un usuario MySQL por módulo (`sa_<modulo>`) con escritura **solo** sobre sus tablas. Las lecturas
  cruzadas que quedan se otorgan explícitamente con el comentario `-- DEUDA`. Una prueba verifica que el
  script versionado coincide con el código.

### 1.4 Resultado medido

Herramienta: `python herramientas/acoplamiento_datos.py [--detalle]`. Cuenta cada referencia SQL
(`FROM/JOIN/INTO/UPDATE`) a una tabla de otro módulo, más las tablas dinámicas revisadas a mano.

| Origen | Antes (etiqueta `semana-1`) | Después (semana 2) |
|---|---|---|
| compartido (núcleo) | 2 | **0** |
| identidad_acceso | 1 lectura + 1 escritura (`docentes`) | **0** |
| organizacion_academica | 18 | 10 |
| banco_preguntas | 42 | 38 |
| diseno_evaluaciones | 35 | 31 |
| evaluacion | 28 | 29 (recibió el conteo de lecturas pendientes que antes hacía Organización) |
| publicacion_ranking | 15 | 15 |
| **Total** | **141 + 1 escritura** | **123 lecturas, 0 escrituras** |

Invariantes que ahora protegen las pruebas
([`tests/test_datos_por_modulo.py`](../../Sistema_Academico/tests/test_datos_por_modulo.py)):

1. Ningún módulo **escribe** en tablas de otro.
2. El núcleo compartido no tiene consultas de negocio.
3. Identidad no lee tablas ajenas.
4. **Trinquete:** las lecturas cruzadas restantes no pueden aumentar ni aparecer entre módulos que hoy no
   dependen entre sí (línea base en [`linea_base_acoplamiento.json`](linea_base_acoplamiento.json)).

### 1.5 Deuda técnica restante y estrategia

Las 123 lecturas cruzadas restantes **no** se reescribieron a ciegas: varias están dentro de transacciones
con `SELECT ... FOR UPDATE` (validar que un área o ciclo esté activo al crear un simulacro, o que la cuenta
sea de un estudiante al vincularla), y cambiarlas sin poder ejecutarlas contra MySQL arriesgaba la
consistencia. Estrategia por tipo:

| Tipo de lectura cruzada | Ejemplo | Estrategia |
|---|---|---|
| Nombres para mostrar (JOIN `areas`, `materias`, `usuarios`) | listados de preguntas, cargas y resultados | Componer en la aplicación con `nombres_*` del contrato (patrón ya aplicado a exámenes y simulacros) |
| Validación transaccional de referencias | `FOR UPDATE` sobre `areas` y `ciclos_preparacion` al crear un simulacro | Validar por contrato antes de la transacción + clave foránea como red de seguridad; o evento de dominio si el dueño cambia el estado |
| Reportes y estadísticas (vistas `vw_*` de Publicación) | ranking, panel del director | Modelo de lectura propio de Publicación (tabla `publicacion_resultados` ya desnormalizada) alimentado por el evento "examen publicado" |
| Cálculo de resultados (Evaluación lee clave y estructura de Diseño) | `calculo_resultados_repositorio` | Puerto `IEstructuraCalificable` en el contrato de Diseño que entregue preguntas, puntajes y clave confirmada |

## 2. Capa API REST (C.1.c y C.1.d)

Cada módulo expone un `Blueprint` en `modulos/<m>/presentacion/api.py` bajo `/api/v1` que **devuelve JSON**.
La web HTML existente se conserva (`web.py`) mientras el cliente nuevo la reemplaza (semana 3).

- Formato común en `compartido/presentacion/api_json.py`: serialización de filas, fechas y decimales, y
  errores uniformes `{"error": "...", "codigo": 4xx}`. Las excepciones de los casos de uso se traducen así:
  `ValueError`→400, `PermissionError`→403, `IntegrityError`→409, error de base de datos→503.
- Autenticación (semana 2): sesión del servidor por `POST /api/v1/auth/sesion` (cookie HttpOnly y
  SameSite=Lax). Toda petición que modifica datos debe ser JSON (415 si no), lo que impide CSRF desde formularios.
  En la semana 3 se agrega JWT.
- 42 rutas: identidad (7), organización (7), banco (5), diseño (7), evaluación (9), publicación (6) y el índice.

## 3. Pruebas de aceptación BDD de la API (C.1.a y C.1.b)

### 3.1 Features Gherkin + pytest-bdd

[`Sistema_Academico/tests/api/features/`](../../Sistema_Academico/tests/api/features/): una Feature por
módulo, escrita en español (`# language: es`), con escenarios de éxito y de error. Por ejemplo:

```gherkin
Escenario: Crear usuario con éxito
  Dado que inicié sesión como "coordinador"
  Cuando envío una petición POST a "/api/v1/usuarios" con el cuerpo:
    """
    {"username": "nuevo.docente", "nombres": "Rosa", "apellidos": "Ccama", "contrasena": "clave-2026", "roles": ["DOCENTE"]}
    """
  Entonces el código de respuesta es 201
  Y el campo "username" de la respuesta es "nuevo.docente"
  Y el módulo Organización Académica registró el perfil docente de "nuevo.docente"
```

Se ejecutan contra la aplicación completa con los **servicios y el dominio reales** y con adaptadores de
persistencia en memoria (dobles *Fake*, [`demo/memoria.py`](../../Sistema_Academico/demo/memoria.py)), sin
MySQL. Resultado: **26 escenarios pasan**.

### 3.2 Colecciones Postman (BDD-style)

[`docs/semana2/postman/`](postman/): 6 colecciones (una por módulo). En cada una, las **carpetas** son
Features y las **peticiones** son Escenarios:

- **GIVEN** → pestaña *Pre-request* (contexto y variables, por ejemplo un usuario único con `Date.now()`);
- **WHEN** → la petición al *endpoint* (`{{baseUrl}}/...`);
- **THEN** → *Post-response* con `pm.test(...)` y `pm.expect(...)`, más el tiempo de respuesta menor a 5 s.

Entornos: `entorno_demo` (`http://127.0.0.1:5050/api/v1`) y `entorno_local_mysql` (`:5000`). La contraseña
de las cuentas de demostración es una variable de tipo `secret`.

Para importarlas en Postman: *Import* → seleccionar los `.json` de la carpeta. Para regenerarlas:
`python docs/semana2/postman/generar_colecciones.py`.

### 3.3 Ejecución de las colecciones como prueba funcional (C.1.e)

```powershell
.\.venv\Scripts\python.exe herramientas\ejecutar_postman.py
```

El script levanta el servidor de demostración limpio, ejecuta las colecciones 01 a 06 en orden con Newman (el
ejecutor de Postman por línea de comandos) y guarda los reportes en [`evidencias/`](evidencias/).

| Colección | Peticiones | Aserciones | Fallos |
|---|---|---|---|
| 01 Identidad y Acceso | 8 | 23 | 0 |
| 02 Organización Académica | 6 | 20 | 0 |
| 03 Banco de Preguntas | 7 | 20 | 0 |
| 04 Diseño de Evaluaciones | 6 | 18 | 0 |
| 05 Evaluación | 10 | 26 | 0 |
| 06 Publicación y Ranking | 6 | 16 | 0 |
| **Total** | **43** | **123** | **0** |

Contra MySQL: inicie `run.py` y ejecute el mismo script con `--entorno entorno_local_mysql`. Los ids
de los escenarios (por ejemplo, el examen 10 o la cartilla 501) corresponden a los datos de demostración y
deben ajustarse a la base real.

## 4. Pruebas unitarias reejecutadas (B.7)

```powershell
cd Sistema_Academico
..\.venv\Scripts\python.exe -m pytest tests -q
```

**178 pruebas pasan**: 113 originales, 26 de arquitectura, 6 de propiedad de datos, 7 de contratos y eventos
(los puertos SQL se prueban sobre SQLite en memoria con **solo** las tablas del módulo dueño) y 26 escenarios
BDD de la API.
