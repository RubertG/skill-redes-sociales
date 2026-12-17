/**
 * Cliente de la API local. Guarda la llave de la sesión y la manda en cada petición.
 * La llave llega en el fragmento (#llave=...) del enlace que abre la terminal: el
 * fragmento no viaja al servidor ni queda en el historial después de leerlo.
 */
const CLAVE_LLAVE = 'panel-redes-llave';
const TIEMPO_MAXIMO_MS = 15000;

export class ApiError extends Error {
  /** @param {number} estado @param {string} mensaje */
  constructor(estado, mensaje) {
    super(mensaje);
    this.name = 'ApiError';
    this.estado = estado;
  }
}

/** Lee la llave del enlace (y la quita de la barra de direcciones) o de la sesión anterior. */
export function prepararLlave() {
  const params = new URLSearchParams(window.location.hash.slice(1));
  const llave = params.get('llave');
  if (llave) {
    localStorage.setItem(CLAVE_LLAVE, llave);
    history.replaceState(null, '', window.location.pathname);
  }
  return Boolean(localStorage.getItem(CLAVE_LLAVE));
}

async function pedir(ruta, { metodo = 'GET', cuerpo } = {}) {
  const control = new AbortController();
  const reloj = setTimeout(() => control.abort(), TIEMPO_MAXIMO_MS);
  const cabeceras = { 'X-Panel-Token': localStorage.getItem(CLAVE_LLAVE) ?? '' };
  if (cuerpo !== undefined) cabeceras['Content-Type'] = 'application/json';
  let resp;
  try {
    resp = await fetch(ruta, {
      method: metodo,
      headers: cabeceras,
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
      signal: control.signal,
      cache: 'no-store',
    });
  } catch (e) {
    const motivo = e instanceof DOMException && e.name === 'AbortError' ? 'El panel tardó demasiado en responder.' : 'No hay conexión con el panel. ¿Sigue abierta su ventana?';
    throw new ApiError(0, motivo);
  } finally {
    clearTimeout(reloj);
  }
  let datos = null;
  try {
    datos = await resp.json();
  } catch {
    // respuesta sin JSON: se informa abajo con el código
  }
  if (!resp.ok) throw new ApiError(resp.status, datos?.error ?? `Error ${resp.status}`);
  return datos;
}

export const api = {
  tablero: () => pedir('/api/tablero'),
  version: () => pedir('/api/version'),
  /**
   * @param {{clase: string, id: string, version: string}} item
   * @param {string} accion
   * @param {Record<string, string>} valores
   */
  accion: (item, accion, valores) =>
    pedir('/api/accion', {
      metodo: 'POST',
      cuerpo: { clase: item.clase, id: item.id, version: item.version, accion, valores },
    }),
};
