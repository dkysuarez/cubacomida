// Datos, preferencias del teléfono y cálculos. Sin nada de pantalla.
const leer = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d } catch { return d } };
const oyentes = new Set();
export const oir = f => { oyentes.add(f); return () => oyentes.delete(f) };
export let D = null;
export const S = {
  prov: leer('prov', 2), mon: leer('mon', 'USD'), fuera: leer('fuera', []), tema: leer('tema', 'auto'), fotos: leer('fotos', true),
  sigo: leer('sigo', {}),
};
export const poner = async (k, v) => {
  if (k === 'prov' && !document.getElementById('datos')) { const antes = S.prov; S.prov = v; try { await cargar() } catch { S.prov = antes; oyentes.forEach(f => f()); return false } }
  S[k] = v; try { localStorage.setItem(k, JSON.stringify(v)) } catch {} if (k === 'tema') vestir(); limpiarMemoria(); oyentes.forEach(f => f()); return true };

export const vestir = () => {
  const o = S.tema === 'oscuro' || (S.tema === 'auto' && matchMedia('(prefers-color-scheme:dark)').matches);
  document.documentElement.dataset.tema = o ? 'oscuro' : 'claro';
  document.querySelector('meta[name=theme-color]').content = o ? '#0d1a16' : '#0c5a43';
};
matchMedia('(prefers-color-scheme:dark)').addEventListener('change', vestir);

export async function cargar() {
  const inc = document.getElementById('datos'), prov = S.prov;
  let d;
  if (inc) d = JSON.parse(inc.textContent);
  else { const r = await fetch(`datos-${prov}.json`); if (!r.ok) throw new Error(r.status); d = await r.json() }
  if (prov !== S.prov) return; // mientras bajaba, eligió otra provincia
  D = d;
  for (const p of D.productos) { p.id = p.t + '/' + p.i; p.v = bonito(p.n); p.b = plano(p.n); if (p.f?.[0] === '/') p.f = D.tiendas[p.t].b + p.f }
}

export const plano = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
// Las tiendas gritan en mayúsculas; aquí se leen normales.
const bonito = n => n.replace(/[⭐❤️💛]/gu, '').replace(/[A-ZÁÉÍÓÚÑÜ´]{2,}/g, (w, i) =>
  i && /^(DE|DEL|CON|SIN|EN|Y|LA|EL|LOS|LAS|PARA|POR|KG|GR|ML|LB|LBS|CL|OZ|UND|UNDS|NI|AL)$/.test(w) ? w.toLowerCase() : w === 'MDM' ? w : w[0] + w.slice(1).toLowerCase()).replace(/\s+/g, ' ').trim();

export const UN = { lb: 'libra', l: 'litro', ud: 'huevo', rollo: 'rollo' };
// La pasta dental se compara por tubo de 100 ml, no por litro.
const chico = k => D.tipos[k].u === 'l' && D.tipos[k].q <= .1;
export const un = k => chico(k) ? '100 ml' : UN[D.tipos[k].u];
export const tasa = () => S.mon === 'CUP' ? D.tasas.cup_por_eur : S.mon === 'USD' ? D.tasas.usd_por_eur : 1;
export const dinero = e => { const v = e * tasa(); return S.mon === 'CUP' ? Math.round(v).toLocaleString('es-CU') + ' CUP' : S.mon === 'USD' ? '$' + v.toFixed(2) : v.toFixed(2) + ' €' };
export const fecha = f => new Date(f + 'T12:00').toLocaleDateString('es', { day: 'numeric', month: 'long' });
export const provincia = () => D.provincias[S.prov];
export const trae = p => chico(p.k) ? '' : `${+p.c.toFixed(1)} ${{ lb: 'libras', l: 'litros', ud: 'huevos', rollo: 'rollos' }[D.tipos[p.k].u]}`.replace(/^1 (\w+)s$/, '1 $1');
export const por = p => p.e / p.c * (chico(p.k) ? .1 : 1);

let mem = {};
const limpiarMemoria = () => { mem = {} };
const recordar = (k, f) => mem[k] ??= f();
export const visibles = () => recordar('v', () => D.productos.filter(p => p.p.includes(S.prov) && !S.fuera.includes(p.t)));
const grupos = () => recordar('g', () => {
  const g = {};
  for (const p of visibles()) if (p.k) (g[p.k] ??= []).push(p);
  for (const k in g) g[k].sort((a, b) => por(a) - por(b) || a.e - b.e);
  return g;
});
export const ofertas = k => grupos()[k] || [];
// Los tipos de una categoría: cada tipo va donde está la mayoría de sus productos.
export const tiposDe = g => Object.keys(D.tipos).filter(k => { const o = ofertas(k); return o.length && o.filter(p => p.g === g).length * 2 > o.length }).sort((a, b) => ofertas(b).length - ofertas(a).length);
export const resumen = k => recordar('r' + k, () => { // lo más barato, el promedio y lo más caro
  const o = ofertas(k), prom = o.reduce((s, p) => s + por(p), 0) / o.length;
  return { o, min: por(o[0]), prom, max: por(o[o.length - 1]), tiendas: new Set(o.map(p => p.t)).size };
});
// Lo más barato en un paquete normal de casa, para quien no puede comprar un saco o una caja.
const POCO = { lb: [5.6, 11.1], l: [2, 3], ud: [30, 30], rollo: [12, 12] };
export const poco = k => recordar('q' + k, () => POCO[D.tipos[k].u]?.map(m => ofertas(k).find(p => p.c <= m)).find(Boolean));
const media = k => recordar('m' + k, () => { const v = ofertas(k).map(por), n = v.length >> 1; return v.length < 3 ? null : v.length % 2 ? v[n] : (v[n - 1] + v[n]) / 2 });

// "Buen precio" si está 10% o más por debajo de lo normal entre los parecidos; "Está caro" si 15% o más por encima.
export function juicio(p) {
  const m = p.k && media(p.k);
  if (!m) return null;
  const x = por(p) / m - 1, pct = Math.round(Math.abs(x) * 100), como = D.tipos[p.k].n.toLowerCase();
  return x <= -.1 ? { c: 'bien', t: 'Buen precio', i: 'bien', x, d: `Sale ${pct}% más barato que lo normal en ${como}.` }
    : x >= .15 ? { c: 'caro', t: 'Está caro', i: 'sube', x, d: `Sale ${pct}% más caro que lo normal en ${como}.` }
      : { c: 'normal', t: 'Normal', i: 'igual', x, d: `Cuesta más o menos lo normal en ${como}.` };
}
export function cambio(p) {
  if (!p.h) return null;
  const [f, a] = p.h[0], x = Math.round((p.e / a - 1) * 100);
  return { x, t: x ? `${x < 0 ? 'Bajó' : 'Subió'} ${Math.abs(x)}% desde el ${fecha(f)}` : `Cuesta lo mismo que el ${fecha(f)}` };
}
export const minimos = k => { // el mejor precio de cada día en las tiendas elegidas
  const t = new Set(ofertas(k).map(p => p.t)), d = {};
  for (const [f, ti, m] of D.serie[k] || []) if (t.has(ti)) d[f] = Math.min(d[f] ?? Infinity, m * (chico(k) ? .1 : 1));
  return Object.entries(d).sort();
};
// --- Contacto ---
// La misma regla que enlace() en construir.py.
const guiones = n => plano(n).replace(/[×–—]/g, c => c === '×' ? 'x' : '-').replace(/[^a-z0-9\s-]/g, '').replace(/[\s-]+/g, '-').replace(/^-|-$/g, '');
export const publicacion = p => p.u?.startsWith('https://') ? p.u : D.tiendas[p.t].m === 'CUP' ? D.tiendas[p.t].b : D.tiendas[p.t].b + (p.u ?? D.tiendas[p.t].a.replace('{s}', () => guiones(p.n)).replace('{i}', p.i));
export const telefono = n => n.startsWith('53') ? `+53 ${n.slice(2)}` : n.startsWith('34') ? `+34 ${n.slice(2).replace(/(\d{3})(?=\d)/g, '$1 ')}` : n.startsWith('1') ? `+1 ${n.slice(1, 4)} ${n.slice(4, 7)} ${n.slice(7)}` : '+' + n;
export const escribir = (n, p) => `https://wa.me/${n}?text=` + encodeURIComponent(p
  ? `Hola, vi en CubaComida: ${p.v}, a ${D.tiendas[p.t].m === 'CUP' ? Math.round(p.e * D.tasas.cup_por_eur) + ' CUP' : D.tiendas[p.t].m === 'USD' ? '$' + (p.e * D.tasas.usd_por_eur).toFixed(2) : p.e.toFixed(2) + ' €'}. ¿Está disponible${p.p.includes(S.prov) ? ` para entregar en ${provincia()}` : ''}?\n${publicacion(p)}`
  : 'Hola, los encontré en CubaComida y quiero hacer una pregunta.');

export const seguir = p => { const s = { ...S.sigo }; if (s[p.id]) delete s[p.id]; else s[p.id] = [D.tiendas[p.t].f, p.e]; poner('sigo', s) };
