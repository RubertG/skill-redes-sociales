/** Formatos de fecha y nombres para mostrar. Sin estado. */

const SIGLAS = { instagram: 'IG', tiktok: 'TT', facebook: 'FB', youtube: 'YT' };
const NOMBRES = { instagram: 'Instagram', tiktok: 'TikTok', facebook: 'Facebook', youtube: 'YouTube' };

export const siglaRed = (red) => SIGLAS[red] ?? red.slice(0, 2).toUpperCase();
export const nombreRed = (red) => NOMBRES[red] ?? red.charAt(0).toUpperCase() + red.slice(1);

/** 'AAAA-MM-DD' o 'AAAA-MM-DDTHH:MM' -> Date local (sin desfase de zona). */
export function aFecha(txt) {
  const [f, hora = '00:00'] = txt.split('T');
  const [a, m, d] = f.split('-').map(Number);
  const [hh, mm] = hora.split(':').map(Number);
  return new Date(a, m - 1, d, hh || 0, mm || 0);
}

/** Date -> 'AAAA-MM-DD' local. */
export function isoDia(fecha) {
  const m = String(fecha.getMonth() + 1).padStart(2, '0');
  const d = String(fecha.getDate()).padStart(2, '0');
  return `${fecha.getFullYear()}-${m}-${d}`;
}

const fmtCorta = new Intl.DateTimeFormat('es', { day: 'numeric', month: 'short' });
const fmtHora = new Intl.DateTimeFormat('es', { hour: '2-digit', minute: '2-digit' });
export const fmtMes = new Intl.DateTimeFormat('es', { month: 'long', year: 'numeric' });

/** Fecha corta para tarjetas: "20 dic" o "20 dic · 18:00". */
export function fechaCorta(txt) {
  if (!txt) return '';
  const f = aFecha(txt);
  return txt.includes('T') ? `${fmtCorta.format(f)} · ${fmtHora.format(f)}` : fmtCorta.format(f);
}

/** "hace 5 s" para el indicador de sincronización. */
export function hace(ms) {
  const s = Math.max(0, Math.round(ms / 1000));
  if (s < 60) return `hace ${s} s`;
  return `hace ${Math.round(s / 60)} min`;
}
