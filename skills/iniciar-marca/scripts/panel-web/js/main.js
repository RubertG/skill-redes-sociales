/**
 * Arranque del panel: estado, vistas, filtros, arrastre y sincronización con las fichas.
 *
 * Sincronización: cada pocos segundos se pregunta al servidor por la "versión" de las
 * fichas. Si cambió (por ejemplo, porque se aprobó algo desde la terminal con Claude),
 * se recarga el tablero. Así una aprobación hecha en cualquiera de los dos lados se ve
 * en el otro sin repetir el paso.
 */
import { ejecutarAccion } from './acciones.js';
import { api, ApiError, prepararLlave } from './api.js';
import { avisar } from './avisos.js';
import { activarArrastre } from './arrastre.js';
import { mesDe, pintarCalendario } from './calendario.js';
import { abrirFicha, dialogoAbierto } from './dialogo.js';
import { h, porId } from './dom.js';
import { hace, nombreRed } from './formato.js';
import { crearStore, filtrar } from './store.js';
import { pintarTablero } from './tablero.js';

const INTERVALO_SYNC_MS = 2500;

const store = crearStore({
  tablero: null,
  vista: 'tablero',
  filtros: { red: '', tipo: '', texto: '' },
  mes: '',
  ocupado: null,
  arrastrando: false,
});

let ultimaSync = 0;
let errorSync = '';
let repintarPendiente = false;
let recargando = null;

const app = {
  store,
  recargar,
  sinLlave: () => {
    porId('bloqueo').hidden = false;
  },
};

/* ---------- datos ---------- */

async function recargar() {
  // Si ya hay una recarga en curso, se reutiliza (evita carreras entre sync y acciones).
  recargando ??= (async () => {
    try {
      const tablero = await api.tablero();
      const e = store.get();
      errorSync = '';
      ultimaSync = Date.now();
      store.set({ tablero, mes: e.mes || mesDe(tablero.hoy) });
    } catch (err) {
      errorSync = err instanceof Error ? err.message : String(err);
      if (err instanceof ApiError && err.estado === 401) app.sinLlave();
    } finally {
      recargando = null;
      pintarSync();
    }
  })();
  return recargando;
}

async function sincronizar() {
  const e = store.get();
  if (document.hidden || e.ocupado || e.arrastrando || !e.tablero) return;
  try {
    const { version } = await api.version();
    errorSync = '';
    if (version !== store.get().tablero?.version) {
      await recargar();
    } else {
      ultimaSync = Date.now();
    }
  } catch (err) {
    errorSync = err instanceof Error ? err.message : String(err);
  }
  pintarSync();
}

/* ---------- pintar ---------- */

function pintarSync() {
  const el = porId('estado-sync');
  el.classList.toggle('estado-sync--ok', !errorSync && ultimaSync > 0);
  el.classList.toggle('estado-sync--error', Boolean(errorSync));
  const texto = el.querySelector('.estado-sync__texto');
  if (texto) texto.textContent = errorSync || (ultimaSync ? `Al día · ${hace(Date.now() - ultimaSync)}` : 'Conectando…');
}

function pintarCabecera(tablero) {
  porId('nombre-marca').textContent = tablero.marca.nombre;
  document.title = `Planificación · ${tablero.marca.nombre}`;
  const logo = /** @type {HTMLImageElement} */ (porId('logo'));
  if (tablero.marca.logo && logo.hidden) {
    logo.src = '/marca/logo';
    logo.alt = `Logo de ${tablero.marca.nombre}`;
    logo.hidden = false;
  }
}

function opciones(select, valores, etiqueta) {
  const actual = select.value;
  select.replaceChildren(h('option', { texto: select.dataset.todas, attrs: { value: '' } }), ...valores.map((v) => h('option', { texto: etiqueta(v), attrs: { value: v } })));
  select.value = valores.includes(actual) ? actual : '';
}

function pintarFiltros(e) {
  const { tablero } = e;
  const tipos = [...new Set([...tablero.tarjetas, ...tablero.espacios].map((t) => t.tipo))].sort((a, b) => a.localeCompare(b, 'es'));
  opciones(porId('filtro-red'), tablero.redes, nombreRed);
  opciones(porId('filtro-tipo'), tipos, (t) => t);
  const total = tablero.tarjetas.length;
  const visibles = filtrar(tablero.tarjetas, e.filtros).length;
  porId('resumen-filtros').textContent = visibles === total ? `${total} piezas` : `${visibles} de ${total} piezas`;
}

function pintar(e) {
  if (!e.tablero) return;
  if (e.arrastrando) {
    repintarPendiente = true; // no reemplazar el DOM en mitad de un arrastre
    return;
  }
  repintarPendiente = false;
  pintarCabecera(e.tablero);
  pintarFiltros(e);
  const vTablero = porId('vista-tablero');
  const vCalendario = porId('vista-calendario');
  vTablero.hidden = e.vista !== 'tablero';
  vCalendario.hidden = e.vista !== 'calendario';
  for (const b of document.querySelectorAll('[data-vista]')) b.setAttribute('aria-pressed', String(b.dataset.vista === e.vista));
  if (e.vista === 'tablero') pintarTablero(vTablero, e);
  else pintarCalendario(vCalendario, e, (mes) => store.set({ mes }));
}

/* ---------- interacción ---------- */

function buscarItem(clave) {
  const t = store.get().tablero;
  if (!t) return null;
  return [...t.tarjetas, ...t.espacios].find((x) => `${x.clase}:${x.id}` === clave) ?? null;
}

function abrir(clave) {
  const item = buscarItem(clave);
  if (item) abrirFicha(item, (accion) => ejecutarAccion(app, item, accion));
}

/** Crear algo nuevo (p. ej. una idea) desde el botón «+» de una columna. */
function crear(accionId) {
  const accion = store.get().tablero?.crear?.find((a) => a.id === accionId);
  if (!accion) return;
  const item = { clase: 'nueva', id: accion.destino, version: '', titulo: accion.etiqueta };
  ejecutarAccion(app, item, accion);
}

function conectarEventos() {
  document.addEventListener('click', (e) => {
    const nuevo = e.target instanceof Element ? e.target.closest('[data-crear]') : null;
    if (nuevo && !dialogoAbierto()) {
      crear(nuevo.dataset.crear);
      return;
    }
    const el = e.target instanceof Element ? e.target.closest('[data-clave]') : null;
    if (el && !dialogoAbierto()) abrir(el.dataset.clave);
  });
  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    const el = e.target instanceof Element ? e.target.closest('article[data-clave]') : null;
    if (!el) return;
    e.preventDefault();
    abrir(el.dataset.clave);
  });
  for (const b of document.querySelectorAll('[data-vista]')) {
    b.addEventListener('click', () => store.set({ vista: b.dataset.vista === 'calendario' ? 'calendario' : 'tablero' }));
  }
  const filtro = (id, clave) => {
    const el = /** @type {HTMLInputElement} */ (porId(id));
    el.dataset.todas = el.options?.[0]?.textContent ?? '';
    el.addEventListener('input', () => store.set({ filtros: { ...store.get().filtros, [clave]: el.value } }));
  };
  filtro('filtro-red', 'red');
  filtro('filtro-tipo', 'tipo');
  filtro('filtro-texto', 'texto');

  activarArrastre({
    buscar: buscarItem,
    alSoltar: (item, accion, valores) => ejecutarAccion(app, item, accion, valores),
    alCambiar: (arrastrando) => {
      store.set({ arrastrando });
      if (!arrastrando && repintarPendiente) pintar(store.get());
    },
  });

  document.addEventListener('visibilitychange', () => {
    if (!document.hidden) sincronizar();
  });
}

/* ---------- inicio ---------- */

function iniciar() {
  if (!prepararLlave()) {
    app.sinLlave();
    return;
  }
  store.suscribir(pintar);
  conectarEventos();
  recargar().then(() => {
    if (errorSync) avisar(errorSync, 'peligro');
  });
  setInterval(sincronizar, INTERVALO_SYNC_MS);
  setInterval(pintarSync, 1000);
}

iniciar();
