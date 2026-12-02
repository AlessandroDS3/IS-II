-- Generado con: python herramientas/acoplamiento_datos.py --permisos  (no editar a mano)
-- Un usuario MySQL por módulo: cada uno solo administra las tablas que le pertenecen.
-- Reemplace CAMBIAR_<MODULO> por contraseñas propias antes de ejecutarlo.

-- ===== identidad_acceso
CREATE USER IF NOT EXISTS 'sa_identidad_acceso'@'localhost' IDENTIFIED BY 'CAMBIAR_IDENTIDAD_ACCESO';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.usuarios TO 'sa_identidad_acceso'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.roles TO 'sa_identidad_acceso'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.usuario_roles TO 'sa_identidad_acceso'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.permisos TO 'sa_identidad_acceso'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.rol_permisos TO 'sa_identidad_acceso'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.paneles TO 'sa_identidad_acceso'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.rol_paneles TO 'sa_identidad_acceso'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.coordinadores TO 'sa_identidad_acceso'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.directores TO 'sa_identidad_acceso'@'localhost';

-- ===== organizacion_academica
CREATE USER IF NOT EXISTS 'sa_organizacion_academica'@'localhost' IDENTIFIED BY 'CAMBIAR_ORGANIZACION_ACADEMICA';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.estudiantes TO 'sa_organizacion_academica'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.docentes TO 'sa_organizacion_academica'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.areas TO 'sa_organizacion_academica'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.ejes_tematicos TO 'sa_organizacion_academica'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.materias TO 'sa_organizacion_academica'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.docente_materias TO 'sa_organizacion_academica'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.estudiante_area_historial TO 'sa_organizacion_academica'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.ciclos_preparacion TO 'sa_organizacion_academica'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.grupos_academicos TO 'sa_organizacion_academica'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.estudiante_grupo_historial TO 'sa_organizacion_academica'@'localhost';
GRANT SELECT ON sistema_evaluacion.roles TO 'sa_organizacion_academica'@'localhost';  -- DEUDA: tabla de identidad_acceso
GRANT SELECT ON sistema_evaluacion.usuario_roles TO 'sa_organizacion_academica'@'localhost';  -- DEUDA: tabla de identidad_acceso
GRANT SELECT ON sistema_evaluacion.usuarios TO 'sa_organizacion_academica'@'localhost';  -- DEUDA: tabla de identidad_acceso

-- ===== banco_preguntas
CREATE USER IF NOT EXISTS 'sa_banco_preguntas'@'localhost' IDENTIFIED BY 'CAMBIAR_BANCO_PREGUNTAS';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.preguntas TO 'sa_banco_preguntas'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.pregunta_versiones TO 'sa_banco_preguntas'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.alternativas_pregunta TO 'sa_banco_preguntas'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.temas TO 'sa_banco_preguntas'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.pregunta_tema TO 'sa_banco_preguntas'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.revisiones_pregunta TO 'sa_banco_preguntas'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.pregunta_areas TO 'sa_banco_preguntas'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.pregunta_imagenes TO 'sa_banco_preguntas'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_banco_preguntas_activo TO 'sa_banco_preguntas'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_analisis_preguntas TO 'sa_banco_preguntas'@'localhost';
GRANT SELECT ON sistema_evaluacion.areas TO 'sa_banco_preguntas'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.detalle_resultado TO 'sa_banco_preguntas'@'localhost';  -- DEUDA: tabla de evaluacion
GRANT SELECT ON sistema_evaluacion.docente_materias TO 'sa_banco_preguntas'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.docentes TO 'sa_banco_preguntas'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.ejes_tematicos TO 'sa_banco_preguntas'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.examen_preguntas TO 'sa_banco_preguntas'@'localhost';  -- DEUDA: tabla de diseno_evaluaciones
GRANT SELECT ON sistema_evaluacion.examenes TO 'sa_banco_preguntas'@'localhost';  -- DEUDA: tabla de diseno_evaluaciones
GRANT SELECT ON sistema_evaluacion.materias TO 'sa_banco_preguntas'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.simulacros TO 'sa_banco_preguntas'@'localhost';  -- DEUDA: tabla de diseno_evaluaciones
GRANT SELECT ON sistema_evaluacion.usuarios TO 'sa_banco_preguntas'@'localhost';  -- DEUDA: tabla de identidad_acceso
GRANT SELECT ON sistema_evaluacion.versiones_examen TO 'sa_banco_preguntas'@'localhost';  -- DEUDA: tabla de diseno_evaluaciones
GRANT SELECT ON sistema_evaluacion.vw_resultados_publicados TO 'sa_banco_preguntas'@'localhost';  -- DEUDA: tabla de publicacion_ranking

-- ===== diseno_evaluaciones
CREATE USER IF NOT EXISTS 'sa_diseno_evaluaciones'@'localhost' IDENTIFIED BY 'CAMBIAR_DISENO_EVALUACIONES';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.simulacros TO 'sa_diseno_evaluaciones'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.examenes TO 'sa_diseno_evaluaciones'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.versiones_examen TO 'sa_diseno_evaluaciones'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.examen_ejes TO 'sa_diseno_evaluaciones'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.distribucion_examen TO 'sa_diseno_evaluaciones'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.examen_preguntas TO 'sa_diseno_evaluaciones'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.revisiones_clave TO 'sa_diseno_evaluaciones'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.plantilla_respuestas TO 'sa_diseno_evaluaciones'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.configuracion_puntaje TO 'sa_diseno_evaluaciones'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.historial_configuracion_examen TO 'sa_diseno_evaluaciones'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_simulacros_resumen TO 'sa_diseno_evaluaciones'@'localhost';
GRANT SELECT ON sistema_evaluacion.areas TO 'sa_diseno_evaluaciones'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.cargas_omr TO 'sa_diseno_evaluaciones'@'localhost';  -- DEUDA: tabla de evaluacion
GRANT SELECT ON sistema_evaluacion.cartillas TO 'sa_diseno_evaluaciones'@'localhost';  -- DEUDA: tabla de evaluacion
GRANT SELECT ON sistema_evaluacion.ciclos_preparacion TO 'sa_diseno_evaluaciones'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.ejes_tematicos TO 'sa_diseno_evaluaciones'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.materias TO 'sa_diseno_evaluaciones'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.pregunta_areas TO 'sa_diseno_evaluaciones'@'localhost';  -- DEUDA: tabla de banco_preguntas
GRANT SELECT ON sistema_evaluacion.pregunta_versiones TO 'sa_diseno_evaluaciones'@'localhost';  -- DEUDA: tabla de banco_preguntas
GRANT SELECT ON sistema_evaluacion.preguntas TO 'sa_diseno_evaluaciones'@'localhost';  -- DEUDA: tabla de banco_preguntas
GRANT SELECT ON sistema_evaluacion.publicaciones_examen TO 'sa_diseno_evaluaciones'@'localhost';  -- DEUDA: tabla de publicacion_ranking
GRANT SELECT ON sistema_evaluacion.resultados_examen TO 'sa_diseno_evaluaciones'@'localhost';  -- DEUDA: tabla de evaluacion

-- ===== evaluacion
CREATE USER IF NOT EXISTS 'sa_evaluacion'@'localhost' IDENTIFIED BY 'CAMBIAR_EVALUACION';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.participaciones TO 'sa_evaluacion'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.cartillas TO 'sa_evaluacion'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.procesamiento_cartilla TO 'sa_evaluacion'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.respuestas_detectadas TO 'sa_evaluacion'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.correcciones_manual TO 'sa_evaluacion'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.resultados_examen TO 'sa_evaluacion'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.detalle_resultado TO 'sa_evaluacion'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.resultado_materia TO 'sa_evaluacion'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.cargas_omr TO 'sa_evaluacion'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.historial_cargas_omr TO 'sa_evaluacion'@'localhost';
GRANT EXECUTE ON PROCEDURE sistema_evaluacion.sp_registrar_cartilla TO 'sa_evaluacion'@'localhost';
GRANT EXECUTE ON PROCEDURE sistema_evaluacion.sp_finalizar_recalificacion TO 'sa_evaluacion'@'localhost';
GRANT SELECT ON sistema_evaluacion.areas TO 'sa_evaluacion'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.configuracion_puntaje TO 'sa_evaluacion'@'localhost';  -- DEUDA: tabla de diseno_evaluaciones
GRANT SELECT ON sistema_evaluacion.estudiantes TO 'sa_evaluacion'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.examen_preguntas TO 'sa_evaluacion'@'localhost';  -- DEUDA: tabla de diseno_evaluaciones
GRANT SELECT ON sistema_evaluacion.examenes TO 'sa_evaluacion'@'localhost';  -- DEUDA: tabla de diseno_evaluaciones
GRANT SELECT ON sistema_evaluacion.plantilla_respuestas TO 'sa_evaluacion'@'localhost';  -- DEUDA: tabla de diseno_evaluaciones
GRANT SELECT ON sistema_evaluacion.pregunta_versiones TO 'sa_evaluacion'@'localhost';  -- DEUDA: tabla de banco_preguntas
GRANT SELECT ON sistema_evaluacion.preguntas TO 'sa_evaluacion'@'localhost';  -- DEUDA: tabla de banco_preguntas
GRANT SELECT ON sistema_evaluacion.revisiones_clave TO 'sa_evaluacion'@'localhost';  -- DEUDA: tabla de diseno_evaluaciones
GRANT SELECT ON sistema_evaluacion.usuarios TO 'sa_evaluacion'@'localhost';  -- DEUDA: tabla de identidad_acceso
GRANT SELECT ON sistema_evaluacion.versiones_examen TO 'sa_evaluacion'@'localhost';  -- DEUDA: tabla de diseno_evaluaciones

-- ===== publicacion_ranking
CREATE USER IF NOT EXISTS 'sa_publicacion_ranking'@'localhost' IDENTIFIED BY 'CAMBIAR_PUBLICACION_RANKING';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.publicaciones_examen TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.publicacion_resultados TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.tipos_reporte TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_evaluacion.reportes TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_resultados_publicados TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_resultados_estudiante TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_ranking_examen TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_ranking_area TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_ranking_materia TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_evolucion_estudiante TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_progreso_estudiante TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_progreso_materia_estudiante TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_progreso_area_estudiante TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_estadisticas_examen TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_estadisticas_generales TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_estadisticas_materia TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_estadisticas_grupo TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.vw_historial_ranking TO 'sa_publicacion_ranking'@'localhost';
GRANT EXECUTE ON PROCEDURE sistema_evaluacion.sp_publicar_examen TO 'sa_publicacion_ranking'@'localhost';
GRANT SELECT ON sistema_evaluacion.areas TO 'sa_publicacion_ranking'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.ciclos_preparacion TO 'sa_publicacion_ranking'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.detalle_resultado TO 'sa_publicacion_ranking'@'localhost';  -- DEUDA: tabla de evaluacion
GRANT SELECT ON sistema_evaluacion.estudiantes TO 'sa_publicacion_ranking'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.examen_preguntas TO 'sa_publicacion_ranking'@'localhost';  -- DEUDA: tabla de diseno_evaluaciones
GRANT SELECT ON sistema_evaluacion.examenes TO 'sa_publicacion_ranking'@'localhost';  -- DEUDA: tabla de diseno_evaluaciones
GRANT SELECT ON sistema_evaluacion.materias TO 'sa_publicacion_ranking'@'localhost';  -- DEUDA: tabla de organizacion_academica
GRANT SELECT ON sistema_evaluacion.resultado_materia TO 'sa_publicacion_ranking'@'localhost';  -- DEUDA: tabla de evaluacion
GRANT SELECT ON sistema_evaluacion.simulacros TO 'sa_publicacion_ranking'@'localhost';  -- DEUDA: tabla de diseno_evaluaciones

FLUSH PRIVILEGES;
