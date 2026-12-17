/**
 * Vista Calendario: mes con espacios (lo planificado sin material) y publicaciones con fecha.
 * Arrastrar una pieza a otro día cambia su fecha sugerida; lo programado tiene la fecha
 * del programador y no se mueve desde aquí.
 */
import { boton, insignia, pieza } from './componentes.js';
import { h } from './dom.js';
import { aFecha, fmtMes, isoDia } from './formato.js';
import { filtrar } from './store.js';

const DIAS = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'];
const mayuscula = (t) => t.charAt(0).toLocaleUpperCase('es') + t.slice(1);

/** Lunes de la semana de `fecha`. */
function lunes(fecha) {
  const f = new Date(fecha);
  f.setDate(f.getDate() - ((f.getDay() + 6) % 7));
  return f;
}

/**
 * @param {HTMLElement} contenedor
 * @param {import('./store.js').Estado} estado
 * @param {(mes: string) => void} alCambiarMes
 */
export function pintarCalendario(contenedor, estado, alCambiarMes) {
  const { tablero, filtros, mes } = estado;
  if (!tablero) return;
  const [anio, m] = mes.split('-').map(Number);
  const primero = new Date(anio, m - 1, 1);
  const inicio = lunes(primero);
  const hoy = tablero.hoy;

  const items = filtrar([...tablero.espacios, ...tablero.tarjetas.filter((t) => t.fecha)], filtros);
  /** @type {Map<string, any[]>} */
  const porDia = new Map();
  for (const it of items) {
    const dia = it.fecha.slice(0, 10);
    if (!porDia.has(dia)) porDia.set(dia, []);
    porDia.get(dia).push(it);
  }

  const celdas = [];
  for (let i = 0; i < 42; i += 1) {
    const f = new Date(inicio);
    f.setDate(inicio.getDate() + i);
    if (i === 35 && f.getMonth() !== m - 1) break; // 5 semanas bastan
    const iso = isoDia(f);
    const delDia = (porDia.get(iso) ?? []).sort((a, b) => a.fecha.localeCompare(b.fecha));
    const clases = ['dia', f.getMonth() !== m - 1 && 'dia--fuera', iso === hoy && 'dia--hoy'];
    celdas.push(
      h(
        'li',
        { clase: clases.filter(Boolean).join(' '), datos: { dia: iso }, attrs: { 'aria-label': iso } },
        h('span', { clase: 'dia__numero', texto: f.getDate() }),
        ...delDia.map((it) => pieza(it, !it.fecha_fija && it.acciones.some((a) => a.calendario))),
      ),
    );
  }

  const irA = (delta) => {
    const f = new Date(anio, m - 1 + delta, 1);
    alCambiarMes(`${f.getFullYear()}-${String(f.getMonth() + 1).padStart(2, '0')}`);
  };
  const barra = h(
    'div',
    { clase: 'calendario__barra' },
    boton({ texto: '', icono: 'izquierda', etiqueta: 'Mes anterior', onClick: () => irA(-1) }),
    h('h2', { clase: 'calendario__mes', texto: mayuscula(fmtMes.format(primero)), attrs: { 'aria-live': 'polite' } }),
    boton({ texto: '', icono: 'derecha', etiqueta: 'Mes siguiente', onClick: () => irA(1) }),
    boton({ texto: 'Hoy', variante: 'fantasma', onClick: () => alCambiarMes(hoy.slice(0, 7)) }),
    h(
      'div',
      { clase: 'calendario__leyenda' },
      insignia({ texto: 'Línea punteada: espacio sin material' }),
      insignia({ texto: 'Candado: fecha del programador', icono: 'candado' }),
    ),
  );

  contenedor.replaceChildren(
    h(
      'div',
      { clase: 'calendario' },
      barra,
      h(
        'ul',
        { clase: 'calendario__rejilla', attrs: { 'aria-label': `Calendario de ${fmtMes.format(primero)}` } },
        ...DIAS.map((d) => h('li', { clase: 'calendario__nombre-dia', texto: d, attrs: { 'aria-hidden': 'true' } })),
        ...celdas,
      ),
    ),
  );
}

/** Mes (AAAA-MM) inicial: el de hoy según el servidor. */
export const mesDe = (isoFecha) => isoDia(aFecha(isoFecha)).slice(0, 7);
