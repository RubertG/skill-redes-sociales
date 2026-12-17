/** Avisos breves (toasts) en una región aria-live. */
import { boton } from './componentes.js';
import { h, porId } from './dom.js';

const DURACION_MS = { exito: 4500, info: 5000, atencion: 8000, peligro: 10000 };

/**
 * @param {string} texto
 * @param {'exito'|'info'|'atencion'|'peligro'} [nivel]
 */
export function avisar(texto, nivel = 'info') {
  const region = porId('avisos');
  const aviso = h('div', { clase: `aviso aviso--${nivel}`, attrs: { role: nivel === 'peligro' ? 'alert' : 'status' } });
  const cerrar = () => aviso.remove();
  aviso.append(
    h('p', { clase: 'aviso__texto', texto }),
    boton({ texto: '', variante: 'fantasma', tamano: 'sm', icono: 'cerrar', etiqueta: 'Cerrar aviso', onClick: cerrar }),
  );
  region.append(aviso);
  setTimeout(cerrar, DURACION_MS[nivel]);
}
