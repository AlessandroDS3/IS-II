const $ = id => document.getElementById(id);
const API = '/api/v1';
const CLAVE = 'academico.acceso.v1';
const etiquetas = {id: 'Identificador', dni: 'DNI', codigo: 'Código', area: 'Área', areas: 'Áreas',
  id_examen: 'ID de examen', id_estudiante: 'ID de estudiante', hay_siguiente: 'Hay otra página',
  username: 'Usuario', codigo_estudiante: 'Código de estudiante', q: 'Buscar'};
const rotulo = clave => etiquetas[clave] || (clave[0].toUpperCase() + clave.slice(1)).replaceAll('_', ' ');
let acceso, operaciones = [], modulo, actual, secuencia = 0;
let descargaActiva;

function elemento(tipo, contenido) {
  const nodo = document.createElement(tipo);
  if (contenido !== undefined) nodo.textContent = contenido;
  return nodo;
}
function mensaje(texto = '', error = false) {
  $('mensaje').setAttribute('role', error ? 'alert' : 'status');
  $('mensaje').textContent = texto;
  $('mensaje').classList.toggle('error', error);
}
function salir(aviso = '') {
  secuencia++;
  sessionStorage.removeItem(CLAVE);
  acceso = null;
  history.replaceState(null, '', '/');
  document.title = 'Iniciar sesión';
  $('cuenta').hidden = $('portal').hidden = $('perfiles').hidden = true;
  $('acceso').hidden = false;
  $('formulario').replaceChildren();
  $('resultado').replaceChildren();
  if (descargaActiva) URL.revokeObjectURL(descargaActiva);
  $('login').reset();
  $('login').elements.usuario.focus();
  mensaje(aviso, Boolean(aviso));
}
async function peticion(ruta, opciones = {}, token = acceso?.access_token) {
  const headers = new Headers(opciones.headers);
  if (token) headers.set('Authorization', 'Bearer ' + token);
  const r = await fetch(API + ruta, {...opciones, headers, credentials: 'omit', cache: 'no-store'});
  if (!r.ok) {
    const error = await r.json().catch(() => ({}));
    if (r.status === 401 && token && token === acceso?.access_token) salir('La sesión venció. Vuelve a ingresar.');
    throw Error(error.error || 'No se pudo completar la solicitud.');
  }
  return r;
}
async function abrirPortal() {
  const roles = acceso.cuenta.roles;
  const ruta = location.pathname;
  const rol = ruta === '/' ? (roles.length === 1 ? roles[0] : null) : ruta.slice(1).toUpperCase();
  $('cuenta').hidden = false;
  $('acceso').hidden = true;
  $('cambiar-perfil').hidden = roles.length < 2;
  const nombreRol = r => r.charAt(0) + r.slice(1).toLowerCase();
  $('nombre').textContent = acceso.cuenta.nombre;
  if (!rol || ruta === '/elegir-rol' || !(roles.includes(rol) || (rol === 'COORDINADOR' && roles.includes('DIRECTOR')))) {
    const elegir = !rol || ruta === '/elegir-rol';
    $('perfiles').hidden = false;
    $('portal').hidden = true;
    document.title = $('titulo-perfil').textContent = elegir ? 'Selecciona tu perfil' : 'Acceso denegado (403 Forbidden)';
    if (elegir) history.replaceState(null, '', '/elegir-rol');
    $('enlaces-perfil').replaceChildren(...roles.map(r => {
      const enlace = elemento('a', nombreRol(r));
      enlace.href = '/' + r.toLowerCase();
      return enlace;
    }));
    return;
  }
  history.replaceState(null, '', '/' + rol.toLowerCase());
  document.title = 'Sistema académico · ' + nombreRol(rol);
  $('nombre').textContent = acceso.cuenta.nombre + ' · ' + nombreRol(rol);
  $('perfiles').hidden = true;
  const contrato = await (await peticion('/openapi.json')).json();
  if (!acceso) return;
  operaciones = Object.entries(contrato.paths).flatMap(([ruta, metodos]) =>
    Object.entries(metodos).map(([metodo, op]) => ({...op, ruta, metodo: metodo.toUpperCase()})))
    .filter(op => op['x-rol'] === rol || (rol === 'DIRECTOR' && op['x-rol'] === 'COORDINADOR'));
  const modulos = [...new Set(operaciones.map(op => op.tags[0]))];
  $('cuenta').hidden = $('portal').hidden = false;
  $('acceso').hidden = true;
  $('modulos').replaceChildren();
  for (const nombre of modulos) {
    const boton = elemento('button', nombre);
    boton.onclick = () => seleccionarModulo(nombre);
    $('modulos').append(boton);
  }
  if (modulos.length) seleccionarModulo(modulos[0]);
}
$('login').onsubmit = async evento => {
  evento.preventDefault();
  const boton = $('login').querySelector('button');
  boton.disabled = true;
  try {
    const datos = Object.fromEntries(new FormData($('login')));
    const r = await peticion('/auth/token', {method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(datos)}, null);
    acceso = await r.json();
    sessionStorage.setItem(CLAVE, JSON.stringify(acceso));
    $('login').reset();
    await abrirPortal();
  } catch (e) { mensaje(e.message, true); }
  finally { boton.disabled = false; }
};
$('salir').onclick = () => salir();

function seleccionarModulo(nombre) {
  modulo = nombre;
  $('titulo').textContent = nombre;
  for (const b of $('modulos').children) b.setAttribute('aria-current', b.textContent === nombre ? 'page' : 'false');
  const opciones = operaciones.filter(op => op.tags[0] === modulo);
  $('operacion').replaceChildren(...opciones.map(op => new Option(op.summary, op.operationId)));
  seleccionarOperacion();
}
function entrada(nombre, esquema, requerido) {
  const esLista = esquema.type === 'array';
  const tipo = esLista ? esquema.items : esquema;
  const label = elemento('label', esquema.title || rotulo(nombre));
  let control;
  if (tipo.enum) {
    control = elemento('select');
    control.multiple = esLista;
    if (!esLista) control.add(new Option('Selecciona…', ''));
    for (const v of tipo.enum) control.add(new Option(v, v));
  } else if (esquema.type === 'object') {
    const grupo = elemento('fieldset');
    grupo.dataset.mapa = nombre;
    grupo.append(elemento('legend', esquema.title));
    const agregar = elemento('button', 'Añadir fila');
    agregar.type = 'button';
    agregar.className = 'secundario';
    function fila() {
      const par = elemento('div'); par.className = 'par';
      for (const titulo of ['Número', 'Valor']) {
        const input = elemento('input');
        input.placeholder = titulo;
        input.setAttribute('aria-label', titulo);
        par.append(input);
      }
      grupo.insertBefore(par, agregar);
    }
    agregar.onclick = fila;
    grupo.append(agregar);
    fila();
    return grupo;
  } else {
    control = elemento('input');
    if (tipo.format === 'binary') { control.type = 'file'; control.multiple = esLista; }
    else if (esLista) control.placeholder = 'Valores separados por comas';
    else if (tipo.type === 'integer') { control.type = 'number'; control.min = '1'; control.step = '1'; }
    else if (tipo.format) control.type = tipo.format;
  }
  control.name = nombre;
  control.required = requerido;
  label.append(control);
  return label;
}
function seleccionarOperacion() {
  secuencia++;
  mensaje();
  if (descargaActiva) URL.revokeObjectURL(descargaActiva);
  $('resultado').replaceChildren();
  actual = operaciones.find(op => op.operationId === $('operacion').value);
  const form = $('formulario');
  form.replaceChildren();
  for (const p of actual.parameters) form.append(entrada(p.name, p.schema, p.required));
  const esquema = Object.values(actual.requestBody?.content || {})[0]?.schema;
  for (const [nombre, campo] of Object.entries(esquema?.properties || {})) {
    form.append(entrada(nombre, campo, esquema.required?.includes(nombre)));
  }
  const enviar = elemento('button', actual.summary);
  enviar.type = 'submit';
  form.append(enviar);
  if (actual.metodo === 'GET' && !actual.parameters.some(p => p.required)) form.requestSubmit();
}
$('operacion').onchange = seleccionarOperacion;

function valorCampo(form, nombre, esquema) {
  if (esquema.type === 'object') {
    const pares = {};
    for (const fila of form.querySelector('[data-mapa="' + nombre + '"]').querySelectorAll('.par')) {
      const [clave, valor] = [...fila.children].map(c => c.value.trim());
      if (!clave && !valor) continue;
      if (!clave || !valor || Object.hasOwn(pares, clave)) throw Error('Completa cada fila con un número distinto y su valor.');
      pares[clave] = valor;
    }
    return Object.keys(pares).length ? pares : undefined;
  }
  const c = form.elements.namedItem(nombre);
  if (c.type === 'file') return c.files.length ? (c.multiple ? [...c.files] : c.files[0]) : undefined;
  if (esquema.type === 'array') {
    const valores = c.multiple ? [...c.selectedOptions].map(o => o.value) : c.value.split(',').map(s => s.trim()).filter(Boolean);
    return valores.length ? valores.map(v => esquema.items.type === 'integer' ? Number(v) : v) : undefined;
  }
  if (c.value === '') return undefined;
  return esquema.type === 'integer' ? Number(c.value) : c.value;
}
function presentar(dato) {
  if (dato === null || dato === undefined) return elemento('span','—');
  if (Array.isArray(dato)) {
    if (!dato.length) return elemento('p', 'Sin registros.');
    if (typeof dato[0] !== 'object') return elemento('span', dato.join(', '));
    const columnas = [...new Set(dato.flatMap(Object.keys))];
    const tabla = elemento('table'), cab = tabla.createTHead().insertRow();
    for (const col of columnas) cab.append(elemento('th', rotulo(col)));
    const cuerpo = tabla.createTBody();
    for (const fila of dato) {
      const tr = cuerpo.insertRow();
      for (const col of columnas) {
        const celda = tr.insertCell(), v = fila[col];
        if (v && typeof v === 'object') {
          const detalles = elemento('details');
          detalles.append(elemento('summary','Ver detalle'), presentar(v));
          celda.append(detalles);
        } else celda.append(presentar(v));
      }
    }
    const contenedor = elemento('div'); contenedor.className = 'tabla'; contenedor.append(tabla);
    return contenedor;
  }
  if (typeof dato === 'object') {
    const lista = elemento('dl');
    for (const [k, v] of Object.entries(dato)) {
      const dd = elemento('dd'); dd.append(presentar(v)); lista.append(elemento('dt',rotulo(k)),dd);
    }
    return lista;
  }
  return elemento('span', typeof dato === 'boolean' ? (dato ? 'Sí' : 'No') : String(dato));
}
$('formulario').onsubmit = async evento => {
  evento.preventDefault();
  const op = actual, form = $('formulario'), orden = ++secuencia;
  const boton = form.querySelector('[type=submit]');
  boton.disabled = true;
  $('resultado').replaceChildren();
  mensaje();
  try {
    let ruta = op.ruta;
    const consulta = new URLSearchParams(), opciones = {method: op.metodo};
    for (const p of op.parameters) {
      const v = valorCampo(form,p.name,p.schema);
      if (v === undefined) continue;
      if (p.in === 'path') ruta = ruta.replace('{' + p.name + '}', encodeURIComponent(v));
      else consulta.set(p.name, v);
    }
    if (consulta.size) ruta += '?' + consulta;
    if (op.requestBody) {
      const [mime, {schema}] = Object.entries(op.requestBody.content)[0];
      const datos = {};
      for (const [k, campo] of Object.entries(schema.properties)) {
        const v = valorCampo(form,k,campo);
        if (v !== undefined) datos[k] = v;
      }
      if (mime === 'multipart/form-data') {
        opciones.body = new FormData();
        for (const [k, v] of Object.entries(datos)) for (const item of [].concat(v)) opciones.body.append(k, item);
      } else { opciones.headers = {'Content-Type': mime}; opciones.body = JSON.stringify(datos); }
    }
    const r = await peticion(ruta, opciones);
    if (orden !== secuencia) return;
    if (r.status === 204) { mensaje('Cambios guardados.'); return; }
    if (!r.headers.get('Content-Type')?.includes('application/json')) {
      const archivo = await r.blob();
      if (orden !== secuencia) return;
      if (descargaActiva) URL.revokeObjectURL(descargaActiva);
      descargaActiva = URL.createObjectURL(archivo);
      const enlace = elemento('a', 'Descargar archivo'); enlace.href = descargaActiva;
      enlace.download = /filename="?([^";]+)/i.exec(r.headers.get('Content-Disposition') || '')?.[1] || 'archivo';
      $('resultado').append(enlace);
      return;
    }
    const datos = await r.json();
    if (orden !== secuencia) return;
    for (const [nombre, valor] of Object.entries(datos)) {
      const bloque = elemento('section'); bloque.append(elemento('h2',rotulo(nombre)),presentar(valor));
      $('resultado').append(bloque);
    }
    if (op.metodo !== 'GET') mensaje('Cambios guardados.');
  } catch (e) { if (orden === secuencia) mensaje(e.message, true); }
  finally { boton.disabled = false; }
};
try {
  acceso = JSON.parse(sessionStorage.getItem(CLAVE));
  if (acceso) await abrirPortal();
  else if (location.pathname !== '/') salir();
} catch { salir('Vuelve a iniciar sesión.'); }
