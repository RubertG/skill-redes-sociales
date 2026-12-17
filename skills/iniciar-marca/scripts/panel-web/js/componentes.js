/**
 * Componentes base. Cada pieza visual repetida se construye aquí y solo aquí,
 * para que botones, insignias y tarjetas tengan siempre la misma estructura.
 */
import { h, icono } from './dom.js';
import { fechaCorta, nombreRed, siglaRed } from './formato.js';

/**
 * @param {{texto: string, variante?: 'primario'|'secundario'|'fantasma'|'peligro', tamano?: 'sm',
 *          tipo?: 'button'|'submit', icono?: string, etiqueta?: string, onClick?: (e: Event) => void,
 *          attrs?: Record<string, string|boolean>}} p
 */
export function boton({ texto, variante = 'secundario', tamano, tipo = 'button', icono: ic, etiqueta, onClick, attrs = {} }) {
  const clases = ['boton', `boton--${variante}`, tamano && `boton--${tamano}`, !texto && 'boton--icono'];
  return h(
    'button',
    {
      clase: clases.filter(Boolean).join(' '),
      attrs: { type: tipo, 'aria-label': etiqueta ?? false, ...attrs },
      on: onClick ? { click: onClick } : {},
    },
    ic && icono(ic, 'boton__icono'),
    texto,
  );
}

/** @param {{texto: string, variante?: 'marca'|'red'|'atencion'|'peligro'|'exito', icono?: string, titulo?: string}} p */
export function insignia({ texto, variante, icono: ic, titulo }) {
  return h(
    'span',
    { clase: `insignia${variante ? ` insignia--${variante}` : ''}`, attrs: { title: titulo ?? false } },
    ic && icono(ic, 'insignia__icono'),
    texto,
  );
}

export const insigniaRed = (red) => insignia({ texto: siglaRed(red), variante: 'red', titulo: nombreRed(red) });

/** Insignias de aviso de una tarjeta (aptitud, vencimiento, fallo...). */
export function avisosDe(item) {
  return item.avisos.map((a) =>
    insignia({ texto: a.texto, variante: a.nivel === 'peligro' ? 'peligro' : 'atencion', icono: 'alerta' }),
  );
}

/**
 * Tarjeta del tablero. Es un botón accesible: Enter o clic abre la ficha con sus acciones
 * ("Mover a…"); con el ratón también se arrastra.
 * @param {any} item
 * @param {{arrastrable: boolean, ocupado: boolean}} opciones
 */
export function tarjeta(item, { arrastrable, ocupado }) {
  const clase = ['tarjeta', item.clase === 'espacio' && 'tarjeta--espacio', ocupado && 'tarjeta--trabajando'];
  const fecha = item.fecha
    ? h('span', { clase: 'tarjeta__fecha' }, icono(item.fecha_fija ? 'candado' : 'calendario', 'tarjeta__fecha-icono'), fechaCorta(item.fecha))
    : null;
  return h(
    'li',
    {},
    h(
      'article',
      {
        clase: clase.filter(Boolean).join(' '),
        attrs: {
          tabindex: '0',
          role: 'button',
          draggable: arrastrable ? 'true' : 'false',
          'aria-label': `${item.titulo}. ${item.tipo}${item.red ? `, ${nombreRed(item.red)}` : ''}. Abrir ficha y acciones`,
          'aria-busy': ocupado ? 'true' : false,
        },
        datos: { clave: `${item.clase}:${item.id}` },
      },
      h(
        'div',
        { clase: 'tarjeta__cabeza' },
        insignia({ texto: item.tipo, variante: 'marca' }),
        item.red && insigniaRed(item.red),
      ),
      h('h3', { clase: 'tarjeta__titulo', texto: item.titulo }),
      item.resumen && h('p', { clase: 'tarjeta__resumen', texto: item.resumen }),
      (fecha || item.avisos.length > 0) && h('div', { clase: 'tarjeta__pie' }, fecha, ...avisosDe(item)),
    ),
  );
}

/**
 * Pieza compacta del calendario.
 * @param {any} item
 * @param {boolean} arrastrable
 */
export function pieza(item, arrastrable) {
  const clases = ['pieza', item.clase === 'espacio' && 'pieza--espacio', !arrastrable && 'pieza--fija'];
  const titulo = item.clase === 'espacio' ? `Espacio: ${item.titulo}` : item.titulo;
  return h(
    'button',
    {
      clase: clases.filter(Boolean).join(' '),
      attrs: {
        type: 'button',
        draggable: arrastrable ? 'true' : 'false',
        title: `${titulo} · ${item.tipo}${item.red ? ` · ${nombreRed(item.red)}` : ''}`,
      },
      datos: { clave: `${item.clase}:${item.id}`, columna: item.columna ?? '' },
    },
    item.red && h('span', { clase: 'pieza__red', texto: siglaRed(item.red) }),
    h('span', { clase: 'pieza__titulo', texto: titulo }),
  );
}

/** Estado vacío de una lista. */
export const vacio = (texto) => h('li', { clase: 'vacio', texto });
