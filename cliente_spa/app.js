// Cliente SPA del Sistema Académico (semana 3: frontend desacoplado del backend).
// Solo usa la API REST (/api/v1) con un token JWT; no depende de plantillas ni de la sesión del servidor.
'use strict';

const API = (window.CONFIG_SPA && window.CONFIG_SPA.apiBase) || '/api/v1';
const CLAVE_SESION = 'sistema_academico_token';
const $ = (selector) => document.querySelector(selector);

const estado = { token: sessionStorage.getItem(CLAVE_SESION), usuario: null, vista: null };

// ------------------------------------------------------------------ utilidades
function escapar(valor) {
  return String(valor ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
}

function avisar(mensaje, tipo = 'error') {
  const aviso = $('#aviso');
  aviso.textContent = mensaje;
  aviso.className = `aviso ${tipo}`;
  aviso.hidden = !mensaje;
}

async function api(metodo, ruta, cuerpo) {
  const opciones = { method: metodo, headers: { Accept: 'application/json' } };
  if (estado.token) opciones.headers.Authorization = `Bearer ${estado.token}`;
  if (cuerpo !== undefined) {
    opciones.headers['Content-Type'] = 'application/json';
    opciones.body = JSON.stringify(cuerpo);
  }
  const respuesta = await fetch(API + ruta, opciones);
  const datos = respuesta.status === 204 ? null : await respuesta.json().catch(() => null);
  if (respuesta.status === 401 && estado.token) {
    cerrarSesion('Su sesión venció. Vuelva a iniciar sesión.');
    throw new Error('Sesión vencida');
  }
  if (!respuesta.ok) throw new Error((datos && datos.error) || `Error ${respuesta.status}`);
  return datos;
}

function tabla(columnas, filas, vacio = 'Sin registros.') {
  if (!filas || !filas.length) return `<p class="vacio">${escapar(vacio)}</p>`;
  const encabezado = columnas.map(([, titulo, num]) => `<th${num ? ' class="num"' : ''}>${escapar(titulo)}</th>`).join('');
  const cuerpo = filas.map((fila) => `<tr>${columnas.map(([clave, , num]) =>
    `<td${num ? ' class="num"' : ''}>${escapar(typeof clave === 'function' ? clave(fila) : fila[clave])}</td>`).join('')}</tr>`).join('');
  return `<table><thead><tr>${encabezado}</tr></thead><tbody>${cuerpo}</tbody></table>`;
}

const numero = (valor) => (valor === null || valor === undefined ? '' : Number(valor).toLocaleString('es-PE', { maximumFractionDigits: 2 }));

// ------------------------------------------------------------------ vistas por rol
const VISTAS = {
  panel: {
    titulo: 'Panel', roles: ['COORDINADOR'],
    async mostrar() {
      const p = await api('GET', '/coordinador/pendientes');
      const kpi = (valor, texto) => `<div class="kpi"><strong>${escapar(valor)}</strong><span>${escapar(texto)}</span></div>`;
      return `<h1>Pendientes del coordinador</h1><div class="kpis" id="pendientes">
        ${kpi(p.preguntas, 'Preguntas por revisar')}${kpi(p.lecturas, 'Lecturas por revisar')}
        ${kpi(p.calculos, 'Cálculos por revisar')}${kpi(p.publicaciones, 'Resultados por publicar')}</div>`;
    },
  },
  estudiantes: {
    titulo: 'Estudiantes', roles: ['COORDINADOR'],
    async mostrar(busqueda = '') {
      const lista = await api('GET', `/estudiantes?q=${encodeURIComponent(busqueda)}`);
      return `<h1>Estudiantes</h1>
        <div class="tarjeta"><h2>Registrar estudiante</h2>
          <form id="form-estudiante" class="fila">
            <label>Código <input name="codigo" required></label><label>Nombres <input name="nombres" required></label>
            <label>Apellidos <input name="apellidos" required></label><label>DNI <input name="dni"></label>
            <button type="submit">Registrar</button></form></div>
        <div class="tarjeta"><form id="form-busqueda" class="fila"><label>Buscar <input name="q" value="${escapar(busqueda)}"></label>
          <button type="submit" class="secundario">Buscar</button></form>
          <div id="tabla-estudiantes">${tabla([['codigo_estudiante', 'Código'], ['apellidos', 'Apellidos'], ['nombres', 'Nombres'],
            ['dni', 'DNI'], ['estado', 'Estado']], lista)}</div></div>`;
    },
    enlazar() {
      $('#form-busqueda').addEventListener('submit', (e) => { e.preventDefault(); mostrarVista('estudiantes', new FormData(e.target).get('q')); });
      $('#form-estudiante').addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
          const r = await api('POST', '/estudiantes', Object.fromEntries(new FormData(e.target)));
          await mostrarVista('estudiantes');
          avisar(r.mensaje, 'ok');
        } catch (error) { avisar(error.message); }
      });
    },
  },
  simulacros: {
    titulo: 'Simulacros', roles: ['COORDINADOR'],
    async mostrar() {
      const datos = await api('GET', '/simulacros');
      return `<h1>Simulacros y exámenes</h1>
        <div class="tarjeta"><h2>Simulacros</h2>${tabla([['nombre', 'Simulacro'], ['ciclo', 'Ciclo'], ['fecha', 'Fecha'], ['estado', 'Estado']], datos.simulacros)}</div>
        <div class="tarjeta"><h2>Exámenes</h2>${tabla([['nombre', 'Examen'], ['area', 'Área'], ['estado', 'Estado']], datos.examenes)}</div>`;
    },
  },
  resultados: {
    titulo: 'Resultados', roles: ['COORDINADOR'],
    async mostrar(examen) {
      const examenes = await api('GET', '/examenes');
      const actual = Number(examen || (examenes[0] && examenes[0].id_examen) || 0);
      const opciones = examenes.map((e) => `<option value="${e.id_examen}"${e.id_examen === actual ? ' selected' : ''}>${escapar(e.nombre)} · ${escapar(e.area)}</option>`).join('');
      const [resultados, ranking] = actual ? await Promise.all([api('GET', `/examenes/${actual}/resultados`), api('GET', `/examenes/${actual}/ranking`)]) : [[], []];
      return `<h1>Resultados</h1>
        <div class="tarjeta fila"><label>Examen <select id="examen">${opciones}</select></label>
          <button id="calcular" type="button">Calcular resultados</button></div>
        <div class="tarjeta"><h2>Resultados calculados</h2>${tabla([['estudiante', 'Estudiante'], ['correctas', 'Correctas', true],
          ['incorrectas', 'Incorrectas', true], [(f) => numero(f.puntaje), 'Puntaje', true], ['estado', 'Estado']], resultados, 'Aún no hay resultados calculados.')}</div>
        <div class="tarjeta"><h2>Ranking publicado</h2>${tabla([['posicion', 'Puesto', true], ['estudiante', 'Estudiante'],
          [(f) => numero(f.puntaje), 'Puntaje', true]], ranking, 'El examen aún no está publicado.')}</div>`;
    },
    enlazar() {
      $('#examen').addEventListener('change', (e) => mostrarVista('resultados', e.target.value));
      $('#calcular').addEventListener('click', async () => {
        const examen = $('#examen').value;
        try {
          const r = await api('POST', `/examenes/${examen}/calculo`, {});
          await mostrarVista('resultados', examen);
          const n = r.resultados_calculados;
          avisar(n === 1 ? "Se calculó 1 resultado nuevo." : `Se calcularon ${n} resultados nuevos.`, "ok");
        } catch (error) { avisar(error.message); }
      });
    },
  },
  preguntas: {
    titulo: 'Mis preguntas', roles: ['DOCENTE'],
    async mostrar() {
      const preguntas = await api('GET', '/docente/preguntas');
      return `<h1>Mis preguntas</h1><div class="tarjeta">${tabla([['materia', 'Materia'], ['enunciado', 'Enunciado'], ['estado', 'Estado']], preguntas)}</div>`;
    },
  },
  misResultados: {
    titulo: 'Mis resultados', roles: ['ESTUDIANTE'],
    async mostrar() {
      const resultados = await api('GET', '/estudiante/resultados');
      return `<h1>Mis resultados publicados</h1><div class="tarjeta">${tabla([['correctas', 'Correctas', true], ['incorrectas', 'Incorrectas', true],
        ['blancos', 'En blanco', true], [(f) => numero(f.puntaje), 'Puntaje', true]], resultados, 'Todavía no tiene resultados publicados.')}</div>`;
    },
  },
  estadisticas: {
    titulo: 'Estadísticas', roles: ['DIRECTOR'],
    async mostrar() {
      const datos = await api('GET', '/director/estadisticas');
      const r = datos.resumen;
      const kpi = (valor, texto) => `<div class="kpi"><strong>${escapar(numero(valor))}</strong><span>${escapar(texto)}</span></div>`;
      return `<h1>Estadísticas institucionales</h1><div class="kpis">${kpi(r.estudiantes, 'Estudiantes evaluados')}${kpi(r.promedio, 'Promedio')}
        ${kpi(r.maximo, 'Máximo')}${kpi(r.minimo, 'Mínimo')}</div>`;
    },
  },
};

// El DIRECTOR también accede a las vistas del coordinador (misma regla que el backend).
const puedeVer = (vista) => vista.roles.some((rol) => estado.usuario.roles.includes(rol) || (rol === 'COORDINADOR' && estado.usuario.roles.includes('DIRECTOR')));

async function mostrarVista(nombre, argumento) {
  estado.vista = nombre;
  document.querySelectorAll('#menu button').forEach((b) => b.setAttribute('aria-current', b.dataset.vista === nombre ? 'page' : 'false'));
  const contenedor = $('#vista-contenido');
  try {
    contenedor.innerHTML = await VISTAS[nombre].mostrar(argumento);
    avisar('');
    if (VISTAS[nombre].enlazar) VISTAS[nombre].enlazar();
  } catch (error) {
    contenedor.innerHTML = '';
    avisar(error.message);
  }
}

// ------------------------------------------------------------------ sesión
async function iniciar() {
  if (!estado.token) return mostrarLogin();
  try {
    estado.usuario = await api('GET', '/auth/yo');
  } catch (error) {
    return mostrarLogin();
  }
  const disponibles = Object.entries(VISTAS).filter(([, vista]) => puedeVer(vista));
  $('#menu').innerHTML = disponibles.map(([clave, vista]) => `<button type="button" data-vista="${clave}">${escapar(vista.titulo)}</button>`).join('');
  $('#menu').querySelectorAll('button').forEach((b) => b.addEventListener('click', () => mostrarVista(b.dataset.vista)));
  $('#nombre-usuario').textContent = `${estado.usuario.nombre} · ${estado.usuario.roles.join(', ')}`;
  $('#vista-login').hidden = true;
  $('#menu').hidden = $('#cuenta').hidden = $('#vista-contenido').hidden = false;
  if (disponibles.length) await mostrarVista(disponibles[0][0]);
}

function mostrarLogin() {
  $('#vista-login').hidden = false;
  $('#menu').hidden = $('#cuenta').hidden = $('#vista-contenido').hidden = true;
}

function cerrarSesion(mensaje = '') {
  estado.token = null;
  estado.usuario = null;
  sessionStorage.removeItem(CLAVE_SESION);
  mostrarLogin();
  avisar(mensaje, mensaje ? 'error' : 'ok');
}

$('#form-login').addEventListener('submit', async (evento) => {
  evento.preventDefault();
  try {
    const respuesta = await api('POST', '/auth/token', { usuario: $('#usuario').value, contrasena: $('#contrasena').value });
    estado.token = respuesta.token;
    sessionStorage.setItem(CLAVE_SESION, respuesta.token);
    $('#contrasena').value = '';
    await iniciar();
  } catch (error) {
    avisar(error.message);
  }
});
$('#salir').addEventListener('click', () => cerrarSesion());

iniciar();
