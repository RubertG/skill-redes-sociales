/**
 * Estado único de la página. Las vistas leen de aquí y se vuelven a pintar cuando cambia;
 * nadie modifica el DOM para "adelantarse" al servidor (sin actualización optimista).
 */

/**
 * @typedef {Object} Estado
 * @property {any|null} tablero   respuesta de /api/tablero
 * @property {'tablero'|'calendario'} vista
 * @property {{red: string, tipo: string, texto: string}} filtros
 * @property {string} mes         AAAA-MM visible en el calendario
 * @property {string|null} ocupado id de la tarjeta con una acción en curso
 * @property {boolean} arrastrando
 */

/** @param {Estado} inicial */
export function crearStore(inicial) {
  let estado = inicial;
  const oyentes = new Set();
  return {
    /** @returns {Estado} */
    get: () => estado,
    /** @param {Partial<Estado>} cambios */
    set(cambios) {
      estado = { ...estado, ...cambios };
      for (const fn of oyentes) fn(estado);
    },
    /** @param {(e: Estado) => void} fn */
    suscribir(fn) {
      oyentes.add(fn);
      return () => oyentes.delete(fn);
    },
  };
}

/** Aplica los filtros a una lista de tarjetas o espacios. */
export function filtrar(items, { red, tipo, texto }) {
  const q = texto.trim().toLocaleLowerCase('es');
  return items.filter((t) => {
    if (red && t.red !== red) return false;
    if (tipo && t.tipo !== tipo) return false;
    if (!q) return true;
    return [t.titulo, t.resumen, t.tipo, t.red].some((x) => (x ?? '').toLocaleLowerCase('es').includes(q));
  });
}
