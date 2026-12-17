/** Vista Tablero: una columna por estado del flujo. */
import { boton, tarjeta, vacio } from './componentes.js';
import { h } from './dom.js';
import { filtrar } from './store.js';

/**
 * @param {HTMLElement} contenedor
 * @param {import('./store.js').Estado} estado
 */
export function pintarTablero(contenedor, estado) {
  const { tablero, filtros, ocupado } = estado;
  if (!tablero) return;

  // Conservar el desplazamiento de cada columna y del tablero entre repintados.
  const previo = contenedor.querySelector('.tablero');
  const scrollX = previo?.scrollLeft ?? 0;
  const scrollCol = new Map(
    [...contenedor.querySelectorAll('.columna')].map((c) => [c.dataset.columna, c.querySelector('.columna__lista')?.scrollTop ?? 0]),
  );

  const visibles = filtrar(tablero.tarjetas, filtros);
  const columnas = tablero.columnas.map((col) => {
    const items = visibles.filter((t) => t.columna === col.id);
    const crear = (tablero.crear ?? []).filter((a) => a.destino === col.id);
    const lista = h(
      'ul',
      { clase: 'columna__lista', attrs: { 'aria-label': `Piezas en ${col.titulo}` } },
      ...(items.length
        ? items.map((t) =>
            tarjeta(t, {
              arrastrable: t.acciones.some((a) => a.destino),
              ocupado: ocupado === `${t.clase}:${t.id}`,
            }),
          )
        : [vacio('Nada por aquí')]),
    );
    return h(
      'section',
      { clase: 'columna', datos: { columna: col.id, destino: col.id }, attrs: { 'aria-labelledby': `col-${col.id}` } },
      h(
        'header',
        { clase: 'columna__cabeza' },
        h('span', { clase: 'columna__punto', attrs: { 'aria-hidden': 'true' } }),
        h('h2', { clase: 'columna__titulo', texto: col.titulo, attrs: { id: `col-${col.id}` } }),
        h('span', { clase: 'columna__cuenta', texto: items.length, attrs: { 'aria-label': `${items.length} piezas` } }),
        ...crear.map((a) =>
          boton({ icono: 'mas', etiqueta: a.etiqueta, variante: 'fantasma', tamano: 'sm', attrs: { 'data-crear': a.id, title: a.etiqueta } }),
        ),
      ),
      h('p', { clase: 'columna__ayuda', texto: col.ayuda }),
      lista,
    );
  });

  const ocultas = tablero.ocultas.publicadas_antiguas;
  const nota = h(
    'p',
    { clase: 'tablero__nota' },
    'Arrastra una tarjeta a otra columna para avanzar, o ábrela (clic o Enter) para ver la ficha y sus acciones.',
    ocultas ? ` ${ocultas} publicaciones más antiguas no se muestran.` : '',
  );
  const nuevo = h('div', { clase: 'tablero' }, ...columnas);
  contenedor.replaceChildren(nota, nuevo);
  nuevo.scrollLeft = scrollX;
  for (const c of nuevo.querySelectorAll('.columna')) {
    const lista = c.querySelector('.columna__lista');
    if (lista) lista.scrollTop = scrollCol.get(c.dataset.columna) ?? 0;
  }
}
