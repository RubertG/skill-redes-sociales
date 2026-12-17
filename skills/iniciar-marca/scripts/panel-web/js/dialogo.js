/**
 * Un solo <dialog> nativo para todo: la ficha de una pieza y el formulario de cada acción.
 * Los formularios se construyen a partir de los campos que manda el servidor, así las
 * reglas (qué se pide y qué es obligatorio) viven en un solo lugar: panel.py.
 */
import { avisosDe, boton, insignia, insigniaRed } from './componentes.js';
import { h, porId } from './dom.js';

const dialogo = () => /** @type {HTMLDialogElement} */ (porId('dialogo'));
const normalizar = (t) => t.trim().split(/\s+/).join(' ').toLocaleLowerCase('es');
let contadorCampos = 0;

function mostrar(...hijos) {
  const d = dialogo();
  d.replaceChildren(...hijos);
  if (!d.open) d.showModal();
  const primero = d.querySelector('[autofocus], input, select, textarea, button:not(.boton--fantasma)');
  if (primero instanceof HTMLElement) primero.focus();
}

export function cerrarDialogo() {
  const d = dialogo();
  if (d.open) d.close();
}

export const dialogoAbierto = () => dialogo().open;

function cabeza(titulo, descripcion, ...extra) {
  return h(
    'header',
    { clase: 'dialogo__cabeza' },
    extra.length > 0 && h('div', { clase: 'tarjeta__cabeza' }, ...extra),
    h('h2', { clase: 'dialogo__titulo', texto: titulo, attrs: { id: 'dialogo-titulo' } }),
    descripcion && h('p', { clase: 'dialogo__descripcion', texto: descripcion }),
  );
}

/**
 * Ficha de una pieza con sus acciones: es también el "Mover a…" accesible por teclado.
 * @param {any} item
 * @param {(accion: any) => void} alElegir
 */
export function abrirFicha(item, alElegir) {
  const filas = item.detalle.flatMap((x) => [
    h('dt', { clase: 'detalle__clave', texto: x.etiqueta }),
    h('dd', { clase: 'detalle__valor', texto: x.valor }),
  ]);
  const botones = item.acciones.map((a, i) =>
    boton({
      texto: a.etiqueta,
      variante: a.peligro ? 'peligro' : i === 0 && a.destino ? 'primario' : 'secundario',
      tamano: 'sm',
      onClick: () => alElegir(a),
    }),
  );
  mostrar(
    cabeza(item.titulo, '', insignia({ texto: item.tipo, variante: 'marca' }), item.red && insigniaRed(item.red), ...avisosDe(item)),
    h(
      'div',
      { clase: 'dialogo__cuerpo' },
      filas.length > 0 ? h('dl', { clase: 'detalle' }, ...filas) : h('p', { clase: 'campo__ayuda', texto: 'Sin más datos.' }),
      botones.length > 0 && h('p', { clase: 'seccion-titulo', texto: 'Acciones' }),
      botones.length > 0 && h('div', { clase: 'acciones-lista' }, ...botones),
    ),
    h('footer', { clase: 'dialogo__pie' }, boton({ texto: 'Cerrar', onClick: cerrarDialogo })),
  );
}

function control(c, id) {
  const comunes = { id, name: c.nombre, required: c.requerido, 'aria-describedby': c.ayuda ? `${id}-ayuda` : false };
  if (c.tipo === 'area') {
    const t = h('textarea', { clase: 'campo__control', attrs: { ...comunes, rows: '4' } });
    t.value = c.valor;
    return t;
  }
  if (c.tipo === 'select') {
    const s = h(
      'select',
      { clase: 'campo__control', attrs: comunes },
      ...c.opciones.map((o) => h('option', { texto: o.etiqueta, attrs: { value: o.valor } })),
    );
    const tieneVacia = c.opciones.some((o) => o.valor === '');
    if (!tieneVacia && (!c.requerido || !c.opciones.some((o) => o.valor === c.valor))) {
      s.prepend(h('option', { texto: 'Elige…', attrs: { value: '' } }));
    }
    s.value = c.valor;
    return s;
  }
  const tipos = { fecha: 'date', fechahora: 'datetime-local', url: 'url', texto: 'text' };
  const i = h('input', { clase: 'campo__control', attrs: { ...comunes, type: tipos[c.tipo] ?? 'text', autocomplete: 'off' } });
  i.value = c.tipo === 'fecha' ? c.valor.slice(0, 10) : c.valor;
  return i;
}

function campoFrase(c, id) {
  const entrada = h('input', {
    clase: 'campo__control',
    attrs: { id, name: c.nombre, type: 'text', autocomplete: 'off', spellcheck: 'false', required: c.requerido, 'aria-describedby': `${id}-estado` },
  });
  const estado = h('p', { clase: 'frase__estado', attrs: { id: `${id}-estado` } });
  const actualizar = () => {
    const ok = normalizar(entrada.value) === normalizar(c.esperado);
    estado.textContent = ok ? 'Coincide.' : 'Escribe la frase tal cual aparece arriba.';
    estado.classList.toggle('frase__estado--ok', ok);
  };
  entrada.addEventListener('input', actualizar);
  actualizar();
  return h(
    'div',
    { clase: 'frase' },
    h('label', { clase: 'campo__etiqueta', attrs: { for: id } }, c.etiqueta, c.requerido && h('span', { clase: 'campo__requerido', texto: ' *' })),
    c.ayuda && h('p', { clase: 'campo__ayuda', texto: c.ayuda }),
    h('code', { clase: 'frase__esperada', texto: c.esperado }),
    entrada,
    estado,
  );
}

function campo(c) {
  contadorCampos += 1;
  const id = `campo-${contadorCampos}`;
  if (c.tipo === 'frase') return campoFrase(c, id);
  return h(
    'div',
    { clase: 'campo' },
    h('label', { clase: 'campo__etiqueta', attrs: { for: id } }, c.etiqueta, c.requerido && h('span', { clase: 'campo__requerido', texto: ' *' })),
    control(c, id),
    c.ayuda && h('p', { clase: 'campo__ayuda', texto: c.ayuda, attrs: { id: `${id}-ayuda` } }),
  );
}

/**
 * Formulario de una acción. Se queda abierto mientras el servidor responde y muestra
 * su error aquí mismo (p. ej. frase incorrecta), sin perder lo escrito.
 * @param {any} item
 * @param {any} accion
 * @param {(valores: Record<string,string>) => Promise<void>} enviar  lanza Error con mensaje si falla
 */
export function abrirFormulario(item, accion, enviar) {
  const error = h('p', { clase: 'dialogo__error', attrs: { role: 'alert' } });
  error.hidden = true;
  const confirmar = boton({ texto: accion.etiqueta, variante: accion.peligro ? 'peligro' : 'primario', tipo: 'submit' });
  const forma = h(
    'form',
    { clase: 'dialogo__forma', attrs: { novalidate: true } },
    cabeza(accion.etiqueta, accion.descripcion || item.titulo),
    h(
      'div',
      { clase: 'dialogo__cuerpo' },
      accion.descripcion && item.clase !== 'nueva' && h('p', { clase: 'campo__ayuda', texto: `Pieza: ${item.titulo}` }),
      ...accion.campos.map(campo),
      !accion.campos.length && h('p', { texto: `¿Confirmas «${accion.etiqueta}» para «${item.titulo}»?` }),
      error,
    ),
    h('footer', { clase: 'dialogo__pie' }, boton({ texto: 'Cancelar', onClick: cerrarDialogo }), confirmar),
  );
  forma.addEventListener('submit', async (e) => {
    e.preventDefault();
    const datos = new FormData(forma);
    /** @type {Record<string,string>} */
    const valores = {};
    for (const c of accion.campos) valores[c.nombre] = String(datos.get(c.nombre) ?? '').trim();
    const faltan = accion.campos.filter((c) => c.requerido && !valores[c.nombre]);
    for (const c of accion.campos) {
      forma.elements.namedItem(c.nombre)?.setAttribute('aria-invalid', String(faltan.includes(c)));
    }
    if (faltan.length > 0) {
      error.textContent = `Falta: ${faltan.map((c) => c.etiqueta).join(', ')}.`;
      error.hidden = false;
      return;
    }
    confirmar.disabled = true;
    error.hidden = true;
    try {
      await enviar(valores);
    } catch (err) {
      error.textContent = err instanceof Error ? err.message : String(err);
      error.hidden = false;
    } finally {
      confirmar.disabled = false;
    }
  });
  mostrar(forma);
}
