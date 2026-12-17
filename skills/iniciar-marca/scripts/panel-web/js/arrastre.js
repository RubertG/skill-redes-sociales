/**
 * Arrastrar y soltar (HTML5) con delegación de eventos en todo el documento.
 * Solo se iluminan y aceptan los destinos que el servidor permite para esa pieza:
 * - columnas y zona de archivo: [data-destino] = acción con ese `destino`
 * - días del calendario: [data-dia] = acción `calendario` (cambiar fecha)
 * La alternativa por teclado es la ficha (Enter sobre la tarjeta), con las mismas acciones.
 */

/**
 * @param {{buscar: (clave: string) => any, alSoltar: (item: any, accion: any, valores?: Record<string,string>) => void,
 *          alCambiar: (arrastrando: boolean) => void}} opciones
 */
export function activarArrastre({ buscar, alSoltar, alCambiar }) {
  /** @type {{item: any, destinos: Map<string, any>, calendario: any|null}|null} */
  let actual = null;
  const zonaArchivo = document.getElementById('zona-archivo');

  const objetivo = (el) => (el instanceof Element ? el.closest('[data-destino], [data-dia]') : null);

  function acepta(zona) {
    if (!actual || !zona) return null;
    if (zona.dataset.dia) {
      return actual.calendario && zona.dataset.dia !== actual.item.fecha?.slice(0, 10) ? actual.calendario : null;
    }
    return actual.destinos.get(zona.dataset.destino) ?? null;
  }

  function marcarZonas() {
    for (const zona of document.querySelectorAll('[data-destino], [data-dia]')) {
      const ok = Boolean(acepta(zona));
      const propia = zona.dataset.destino && zona.dataset.destino === actual.item.columna;
      zona.classList.toggle('columna--destino', ok);
      zona.classList.toggle('columna--bloqueada', !ok && !propia && Boolean(zona.dataset.destino));
    }
  }

  function limpiar() {
    for (const el of document.querySelectorAll('.columna--destino, .columna--bloqueada, .columna--sobre, .tarjeta--arrastrando')) {
      el.classList.remove('columna--destino', 'columna--bloqueada', 'columna--sobre', 'tarjeta--arrastrando');
    }
    if (zonaArchivo) zonaArchivo.hidden = true;
    actual = null;
    alCambiar(false);
  }

  document.addEventListener('dragstart', (e) => {
    const origen = e.target instanceof Element ? e.target.closest('[data-clave][draggable="true"]') : null;
    const item = origen ? buscar(origen.dataset.clave) : null;
    if (!origen || !item || !e.dataTransfer) return;
    const destinos = new Map(item.acciones.filter((a) => a.destino).map((a) => [a.destino, a]));
    const calendario = item.fecha_fija ? null : item.acciones.find((a) => a.calendario) ?? null;
    actual = { item, destinos, calendario };
    e.dataTransfer.effectAllowed = 'move';
    e.dataTransfer.setData('text/plain', origen.dataset.clave); // Firefox lo exige
    origen.classList.add('tarjeta--arrastrando');
    if (zonaArchivo) zonaArchivo.hidden = !destinos.has('archivo');
    alCambiar(true);
    // Se marcan después de que el navegador tome la imagen de arrastre.
    requestAnimationFrame(() => actual && marcarZonas());
  });

  document.addEventListener('dragover', (e) => {
    const zona = objetivo(e.target);
    if (!acepta(zona)) return;
    e.preventDefault();
    if (e.dataTransfer) e.dataTransfer.dropEffect = 'move';
  });

  document.addEventListener('dragenter', (e) => {
    const zona = objetivo(e.target);
    if (acepta(zona)) zona.classList.add('columna--sobre');
  });

  document.addEventListener('dragleave', (e) => {
    const zona = objetivo(e.target);
    if (zona && !(e.relatedTarget instanceof Node && zona.contains(e.relatedTarget))) {
      zona.classList.remove('columna--sobre');
    }
  });

  document.addEventListener('drop', (e) => {
    const zona = objetivo(e.target);
    const accion = acepta(zona);
    if (!accion || !actual) return;
    e.preventDefault();
    const { item } = actual;
    const valores = zona.dataset.dia ? { fecha: zona.dataset.dia } : undefined;
    limpiar();
    alSoltar(item, accion, valores);
  });

  document.addEventListener('dragend', () => {
    if (actual) limpiar();
  });
}
