# Semana 3 (14/12): desacoplamiento frontend-backend

Actividades de la práctica cubiertas: **C.2** (migrar la autenticación a tokens sin estado), **C.3** (colecciones
Postman como prueba funcional), **C.4** (nuevo frontend SPA que consume solo la API), **C.5** (pruebas
funcionales con Selenium) y **D** (documentación OpenAPI y Swagger).

```text
         Antes                                        Después
┌──────────────────────────────┐        ┌────────────────────────────┐
│ Flask + Jinja (HTML)         │        │ cliente_spa/ (HTML+JS)     │──┐ Authorization: Bearer <JWT>
│ sesión con cookie            │        └────────────────────────────┘  │ JSON
│ controladores → servicios    │        ┌───────────────────────────────▼────────────┐
│ → repositorios → MySQL       │        │ /api/v1  (un Blueprint REST por módulo)     │
└──────────────────────────────┘        │ módulos: presentación → aplicación → dominio │
                                        │ ← infraestructura (cada uno con sus tablas)  │
                                        └──────────────────────────────────────────────┘
```

## 1. Autenticación sin estado con JWT (C.2)

| Pieza | Archivo | Capa |
|---|---|---|
| Puerto `IEmisorTokens` (emitir y verificar) | `modulos/identidad_acceso/aplicacion/puertos/i_emisor_tokens.py` | Aplicación |
| Adaptador PyJWT (HS256, `iss`, `iat`, `exp`, `sub` obligatorios) | `modulos/identidad_acceso/infraestructura/emisor_tokens_jwt.py` | Infraestructura |
| Caso de uso `TokenAccesoAppService` | `modulos/identidad_acceso/aplicacion/token_acceso_app_service.py` | Aplicación |
| `POST /api/v1/auth/token` y `requiere_autenticacion` | `modulos/identidad_acceso/presentacion/` | Presentación |

Decisiones:

- El token lleva `sub` (usuario), `uid`, `nombre` y `roles`, y vence a la hora (`SISTEMA_JWT_VIGENCIA`). La
  clave es `SISTEMA_JWT_SECRET` (por defecto, la clave de la aplicación).
- En cada petición se verifica la firma **y** que la cuenta siga activa con el mismo id. Los roles se toman de
  la cuenta actual, así que desactivar una cuenta o quitarle un rol surte efecto de inmediato, sin esperar
  a que venza el token.
- El token se guarda en `sessionStorage` del cliente (se borra al cerrar la pestaña) y viaja solo en la
  cabecera `Authorization`. No hay cookie, por lo que no aplica CSRF.
- La sesión con cookie sigue aceptada mientras la web HTML antigua conviva con el cliente nuevo
  (reemplazo progresivo de pantallas).

Pruebas: [`tests/api/features/autenticacion_jwt.feature`](../../Sistema_Academico/tests/api/features/autenticacion_jwt.feature)
(token válido, uso sin cookie, token alterado, cuenta desactivada y rol insuficiente) y la nueva feature
"Autenticación sin estado (JWT)" de la colección Postman 01.

## 2. Documentación OpenAPI y Swagger (D)

Enfoque elegido: **código primero (code first)**, porque la API ya estaba implementada y probada.

- [`herramientas/generar_openapi.py`](../../herramientas/generar_openapi.py) recorre las rutas **reales**
  registradas en Flask y produce
  [`Sistema_Academico/presentacion/openapi/openapi.yaml`](../../Sistema_Academico/presentacion/openapi/openapi.yaml)
  (OpenAPI 3.0.3): 37 rutas, 43 operaciones, 6 etiquetas (una por módulo), esquemas de petición y respuesta, y
  seguridad `bearerAuth` (JWT) y `cookieSesion`.
- **Swagger UI** en `http://127.0.0.1:5000/api/docs` (o `:5050` en la demostración): *Authorize* → pegar el
  token → *Try it out* (captura: [`evidencias/swagger_ui.jpg`](evidencias/swagger_ui.jpg)).
- [`tests/test_openapi.py`](../../Sistema_Academico/tests/test_openapi.py) valida la especificación, falla si una
  ruta nueva no está documentada o si el YAML versionado quedó desactualizado, y exige seguridad Bearer en toda
  ruta protegida.
- Alternativa *design first* (desde Postman, punto D.2): las colecciones de
  [`docs/semana2/postman`](../semana2/postman) se pueden convertir con la colección pública "Postman to OpenAPI"
  (pasos del PDF, páginas 25 a 30) y comparar el resultado con este YAML en https://editor.swagger.io.

## 3. Nuevo frontend: cliente SPA (C.4)

[`cliente_spa/`](../../cliente_spa) (HTML, CSS y JavaScript sin dependencias) es **independiente del
backend**: no usa plantillas Jinja ni sesión, solo `fetch` a `/api/v1` con el token.

- Se sirve en `/app/` por comodidad, pero puede publicarse en cualquier servidor estático: basta configurar
  `apiBase` en `config.js` y el origen en `SISTEMA_CORS_ORIGENES` del backend.
- Las vistas dependen del rol: Coordinador (Panel, Estudiantes, Simulacros, Resultados), Docente (Mis
  preguntas), Estudiante (Mis resultados), Director (Estadísticas y las del coordinador).
- Compone pantallas con datos de **varios módulos a través de la API** (por ejemplo, Resultados combina
  `/examenes` de Diseño, `/examenes/{id}/resultados` de Evaluación y `/ranking` de Publicación). Eso elimina
  el smell 14 (un módulo de backend que usaba el servicio de otro para armar una página).
- Seguridad: todo dato se escapa antes de insertarse en el DOM (se probó con `<b>Tito</b>` como apellido) y,
  si la API responde 401, el cliente borra el token.

Capturas en [`evidencias/`](evidencias/): panel del coordinador, registro de estudiantes y cálculo de resultados.

## 4. Pruebas funcionales con Selenium (C.5)

[`tests/funcionales/test_cliente_spa_selenium.py`](../../Sistema_Academico/tests/funcionales/test_cliente_spa_selenium.py):
levanta la aplicación con datos en memoria y recorre la SPA en Chrome sin interfaz.

| Escenario | Resultado |
|---|---|
| Credenciales incorrectas muestran un error | ✅ |
| El coordinador ve su panel y el menú de su rol; no hay cookie de sesión | ✅ |
| El coordinador registra un estudiante | ✅ |
| El coordinador calcula resultados de un examen | ✅ |
| El estudiante solo ve "Mis resultados" | ✅ |
| Cerrar sesión elimina el token | ✅ |

## 5. Colecciones Postman como prueba funcional (C.3)

```powershell
.\.venv\Scripts\python.exe herramientas\ejecutar_postman.py
```

| Colección | Peticiones | Aserciones | Fallos |
|---|---|---|---|
| 01 Identidad y Acceso (incluye JWT) | 11 | 32 | 0 |
| 02 a 06 (sin cambios respecto de la semana 2) | 35 | 100 | 0 |
| **Total** | **46** | **132** | **0** |

## 6. Estado final de las pruebas

```powershell
cd Sistema_Academico
..\.venv\Scripts\python.exe -m pytest tests -q
```

**193 pruebas pasan**: 113 originales + 26 de arquitectura + 6 de propiedad de datos + 7 de contratos y eventos
+ 31 escenarios BDD de API + 4 de OpenAPI + 6 funcionales con Selenium.
