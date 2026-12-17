/**
 * Ejecutar una acción: pide los datos que falten (diálogo), la manda al servidor y
 * recarga el tablero con lo que quedó escrito en las fichas.
 */
import { api, ApiError } from './api.js';
import { avisar } from './avisos.js';
import { abrirFormulario, cerrarDialogo } from './dialogo.js';

/**
 * @param {{store: any, recargar: () => Promise<void>}} app
 * @param {any} item
 * @param {any} accion
 * @param {Record<string,string>} [valoresDirectos]  p. ej. la fecha al soltar en el calendario
 */
export async function ejecutarAccion(app, item, accion, valoresDirectos) {
  const necesitaDialogo = !valoresDirectos && (accion.campos.length > 0 || accion.peligro);
  if (!necesitaDialogo) {
    cerrarDialogo();
    await enviar(app, item, accion, valoresDirectos ?? {}).catch(() => {});
    return;
  }
  abrirFormulario(item, accion, (valores) => enviar(app, item, accion, valores, true));
}

async function enviar(app, item, accion, valores, desdeDialogo = false) {
  app.store.set({ ocupado: `${item.clase}:${item.id}` });
  try {
    const r = await api.accion(item, accion.id, valores);
    cerrarDialogo();
    avisar(r.mensaje, 'exito');
    for (const a of r.avisos) avisar(a, 'atencion');
  } catch (e) {
    const err = e instanceof ApiError ? e : new ApiError(0, String(e));
    if (err.estado === 409 || err.estado === 401 || !desdeDialogo) {
      cerrarDialogo();
      avisar(err.message, err.estado === 409 ? 'atencion' : 'peligro');
      if (err.estado === 401) app.sinLlave();
      throw err;
    }
    throw err; // el formulario lo muestra sin cerrarse
  } finally {
    app.store.set({ ocupado: null });
    await app.recargar();
  }
}
