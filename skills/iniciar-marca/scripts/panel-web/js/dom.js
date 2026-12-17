/**
 * Ayudas de DOM. Regla del panel: los datos de las fichas nunca pasan por innerHTML;
 * todo texto entra con textContent (lo hace `h`).
 */

/**
 * Crea un elemento.
 * @param {string} etiqueta
 * @param {{clase?: string, texto?: string, attrs?: Record<string, string|boolean|number>,
 *          datos?: Record<string, string>, on?: Record<string, EventListener>}} [props]
 * @param {...(Node|string|null|undefined|false)} hijos
 * @returns {HTMLElement}
 */
export function h(etiqueta, props = {}, ...hijos) {
  const el = document.createElement(etiqueta);
  if (props.clase) el.className = props.clase;
  if (props.texto !== undefined) el.textContent = String(props.texto);
  for (const [k, v] of Object.entries(props.attrs ?? {})) {
    if (v === false || v === null || v === undefined) continue;
    el.setAttribute(k, v === true ? '' : String(v));
  }
  for (const [k, v] of Object.entries(props.datos ?? {})) el.dataset[k] = String(v);
  for (const [evento, fn] of Object.entries(props.on ?? {})) el.addEventListener(evento, fn);
  agregar(el, hijos);
  return el;
}

/** Agrega hijos ignorando vacíos; los textos entran como nodos de texto. */
export function agregar(el, hijos) {
  for (const hijo of hijos.flat()) {
    if (hijo === null || hijo === undefined || hijo === false) continue;
    el.append(hijo instanceof Node ? hijo : document.createTextNode(String(hijo)));
  }
  return el;
}

/** Busca un elemento por id y falla temprano si no existe. */
export function porId(id) {
  const el = document.getElementById(id);
  if (!el) throw new Error(`Falta el elemento #${id}`);
  return el;
}

const SVG = 'http://www.w3.org/2000/svg';
const ICONOS = {
  calendario: ['M7 3v3M17 3v3M4 9h16M5 5h14a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z'],
  alerta: ['M12 9v4M12 17h.01', 'M10.3 3.9 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z'],
  izquierda: ['M15 18l-6-6 6-6'],
  derecha: ['M9 18l6-6-6-6'],
  cerrar: ['M18 6 6 18M6 6l12 12'],
  mas: ['M12 5v14M5 12h14'],
  candado: ['M7 11V8a5 5 0 0 1 10 0v3', 'M5 11h14v10H5z'],
};

/** Icono de trazo (decorativo: aria-hidden). */
export function icono(nombre, clase = '') {
  const svg = document.createElementNS(SVG, 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '2');
  svg.setAttribute('stroke-linecap', 'round');
  svg.setAttribute('stroke-linejoin', 'round');
  svg.setAttribute('aria-hidden', 'true');
  svg.setAttribute('focusable', 'false');
  if (clase) svg.setAttribute('class', clase);
  for (const d of ICONOS[nombre] ?? []) {
    const p = document.createElementNS(SVG, 'path');
    p.setAttribute('d', d);
    svg.append(p);
  }
  return svg;
}
