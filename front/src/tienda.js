// Datos, preferencias del teléfono y cálculos. Sin nada de pantalla.
const leer = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d } catch { return d } };
const oyentes = new Set();
export const oir = f => { oyentes.add(f); return () => oyentes.delete(f) };
export let D = null;
export const S = {
  prov: leer('prov', 2), pago: leer('pago', null), fuera: leer('fuera', []), tema: leer('tema', 'auto'), fotos: leer('fotos', true),
  sigo: leer('sigo', {}), muni: leer('muni', ''),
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
  // Primero el CUP, que es la moneda del país. Donde aún no hay ofertas en CUP, dólares o euros.
  if (!leer('pago', null)) S.pago = D.productos.some(p => grupo(p) === 'CUP' && p.p.includes(prov)) ? 'CUP' : 'USD';
  for (const p of D.productos) { p.id = p.t + '/' + p.i; p.v = bonito(p.n); p.b = plano(p.n); if (p.f?.[0] === '/') p.f = D.tiendas[p.t].b + p.f }
}

export const plano = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
// Las tiendas gritan en mayúsculas; aquí se leen normales.
const bonito = n => n.replace(/[⭐❤️💛]/gu, '').replace(/[A-ZÁÉÍÓÚÑÜ´]{2,}/g, (w, i) =>
  i && /^(DE|DEL|CON|SIN|EN|Y|LA|EL|LOS|LAS|PARA|POR|KG|GR|ML|LB|LBS|CL|OZ|UND|UNDS|NI|AL)$/.test(w) ? w.toLowerCase() : w === 'MDM' ? w : w[0] + w.slice(1).toLowerCase()).replace(/\s+/g, ' ').trim();

// Lo que se paga en CUP y lo que se paga en dólares o euros nunca se comparan entre sí.
export const mon = p => p.m || D.tiendas[p.t].m;
export const grupo = p => mon(p) === 'CUP' ? 'CUP' : 'USD';
export const tasa = m => m === 'CUP' ? D.tasas.cup_por_eur : m === 'USD' ? D.tasas.usd_por_eur : 1;
// Nunca "$": en Cuba también quiere decir pesos.
export const dinero = (e, m = S.pago) => { const v = e * tasa(m); return m === 'CUP' ? Math.round(v).toLocaleString('es-CU') + ' CUP' : m === 'USD' ? v.toFixed(2) + ' USD' : v.toFixed(2) + ' EUR' };
export const precio = p => dinero(p.e, mon(p)); // lo que pide el vendedor, en su moneda
export const enDolares = p => mon(p) === 'EUR' ? `Son ${dinero(p.e, 'USD')}` : '';
// Cuándo se revisó el precio, contado en días de Cuba.
const hoyCuba = () => new Date(Date.now() - 5 * 36e5).toISOString().slice(0, 10);
export const dias = f => Math.round((new Date(hoyCuba()) - new Date(f)) / 864e5);
export const hace = f => { const d = dias(f); return d <= 0 ? 'hoy' : d === 1 ? 'ayer' : `hace ${d} días` };
export const revisado = () => recordar('r', () => visibles().reduce((m, p) => D.tiendas[p.t].f > m ? D.tiendas[p.t].f : m, ''));
export const fecha = f => new Date(f + 'T12:00').toLocaleDateString('es', { day: 'numeric', month: 'long' });
export const provincia = () => D.provincias[S.prov];
let mem = {};
const limpiarMemoria = () => { mem = {} };
const recordar = (k, f) => mem[k] ??= f();
const provincial = () => recordar('pv', () => D.productos.filter(p => p.p.includes(S.prov) && !S.fuera.includes(p.t)));
// El municipio solo cuenta en La Habana, y solo para vendedores que dicen dónde están.
export const muni = () => provincia() === 'La Habana' ? S.muni : '';
export const municipios = () => recordar('mu', () => { const n = {}; for (const p of provincial()) { const z = D.tiendas[p.t].z; if (z) n[z] = (n[z] || 0) + 1 } return n });
const aqui = () => recordar('a', () => muni() ? provincial().filter(p => D.tiendas[p.t].z === S.muni) : provincial());
export const visibles = () => recordar('v', () => aqui().filter(p => grupo(p) === S.pago));
export const conOtraMoneda = () => recordar('o', () => aqui().filter(p => grupo(p) !== S.pago));
const grupos = () => recordar('g', () => {
  const g = {};
  for (const p of visibles()) if (p.k) (g[p.k] ??= []).push(p);
  for (const k in g) g[k].sort((a, b) => a.e - b.e);
  return g;
});
export const ofertas = k => grupos()[k] || [];
// Los tipos de una categoría: cada tipo va donde está la mayoría de sus productos.
export const tiposDe = g => Object.keys(D.tipos).filter(k => { const o = ofertas(k); return o.length && o.filter(p => p.g === g).length * 2 > o.length }).sort((a, b) => ofertas(b).length - ofertas(a).length);

// Se compara como se compra: paquetes del mismo tamaño, por lo que se paga. Nunca un saco contra una bolsa.
const CASA = { lb: 11.1, l: 3, ud: 30, rollo: 12 }; // más que esto es un saco o una caja
const num = x => (+x.toFixed(2)).toLocaleString('es-CU');
const medida = (c, u) => {
  if (u === 'ud') return `${c} ${c === 1 ? 'huevo' : 'huevos'}`;
  if (u === 'rollo') return `${c} rollos`;
  if (u === 'l') return c < .995 ? `${Math.round(c * 1000)} ml` : `${num(c)} ${num(c) === '1' ? 'litro' : 'litros'}`;
  const kg = c / 2.20462, lb = Math.round(c), medio = Math.round(kg * 2) / 2;
  if (medio && Math.abs(kg / medio - 1) < .0015) return medio < 1 ? '500 g' : `${num(medio)} kg`;
  if (lb && Math.abs(c / lb - 1) < .004 || lb === 1 && Math.abs(c - 1) < .015) return `${lb} ${lb === 1 ? 'libra' : 'libras'}`;
  return kg < .995 ? `${Math.round(kg * 1000)} g` : `${num(kg)} kg`;
};
export const tamanos = k => recordar('t' + k, () => {
  const u = D.tipos[k].u, o = ofertas(k), veces = new Map(), r = [];
  for (const p of o) { const m = medida(p.c, u), v = veces.get(m) || { c: p.c, x: 0 }; v.x++; veces.set(m, v) }
  for (const [n, { c }] of [...veces].sort((a, b) => b[1].x - a[1].x || a[1].c - b[1].c)) if (!r.some(t => Math.abs(c / t.c - 1) <= .06)) r.push({ c, n, o: [], grande: c > CASA[u] });
  for (const p of o) r.reduce((m, t) => Math.abs(p.c / t.c - 1) < Math.abs(p.c / m.c - 1) ? t : m).o.push(p);
  for (const t of r) t.v = new Set(t.o.map(p => p.t)).size;
  return r.filter(t => t.o.length).sort((a, b) => a.c - b.c);
});
export const tamano = p => p.k && tamanos(p.k).find(t => t.o.includes(p));
export const rango = t => { const c = t.o.map(p => p.c), u = D.tipos[t.o[0].k].u, a = medida(Math.min(...c), u), b = medida(Math.max(...c), u); return a === b ? `de ${a}` : `de ${a} a ${b}` };
export const mide = p => medida(p.c, D.tipos[p.k].u);
// El tamaño de casa que más vendedores tienen: 1 kg de arroz, 10 libras de pollo, 30 huevos.
export const usual = k => recordar('u' + k, () => { const t = tamanos(k), casa = t.filter(x => !x.grande), poco = casa.filter(x => k === 'pollo' || x.c <= 5.6 || D.tipos[k].u !== 'lb'); return (poco.length ? poco : casa.length ? casa : t).reduce((m, x) => x.v > m.v || x.v === m.v && x.o.length > m.o.length ? x : m) });
const media = t => { const v = t.o.map(p => p.e), n = v.length >> 1; return v.length < 3 ? null : v.length % 2 ? v[n] : (v[n - 1] + v[n]) / 2 };

// "Buen precio" si cuesta 10% o más por debajo de lo normal entre los de su mismo tamaño; "Está caro" si 15% o más por encima.
export const juicio = p => recordar('j' + p.id, () => {
  const t = tamano(p), m = t && media(t);
  if (!m) return { j: null };
  const x = p.e / m - 1, pct = Math.round(Math.abs(x) * 100), como = `${D.tipos[p.k].n.toLowerCase().replace('(mdm)', '(MDM)')} de ${t.n}`;
  return { j: x <= -.1 ? { c: 'bien', t: 'Buen precio', i: 'bien', x, d: `Cuesta ${pct}% menos que lo normal en ${como}.` }
    : x >= .15 ? { c: 'caro', t: 'Está caro', i: 'sube', x, d: `Cuesta ${pct}% más que lo normal en ${como}.` }
      : { c: 'normal', t: 'Normal', i: 'igual', x, d: `Cuesta más o menos lo normal en ${como}.` } };
}).j;
export function cambio(p) {
  if (!p.h) return null;
  const [f, a] = p.h[0], x = Math.round((p.e / a - 1) * 100);
  return { x, t: x ? `${x < 0 ? 'Bajó' : 'Subió'} ${Math.abs(x)}% desde el ${fecha(f)}` : `Cuesta lo mismo que el ${fecha(f)}` };
}
// --- Contacto ---
// La misma regla que enlace() en construir.py.
const guiones = n => plano(n).replace(/[×–—]/g, c => c === '×' ? 'x' : '-').replace(/[^a-z0-9\s-]/g, '').replace(/[\s-]+/g, '-').replace(/^-|-$/g, '');
export const publicacion = p => p.u?.startsWith('https://') ? p.u : D.tiendas[p.t].m === 'CUP' ? D.tiendas[p.t].b : D.tiendas[p.t].b + (p.u ?? D.tiendas[p.t].a.replace('{s}', () => guiones(p.n)).replace('{i}', p.i));
export const telefono = n => n.startsWith('53') ? `+53 ${n.slice(2)}` : n.startsWith('34') ? `+34 ${n.slice(2).replace(/(\d{3})(?=\d)/g, '$1 ')}` : n.startsWith('1') ? `+1 ${n.slice(1, 4)} ${n.slice(4, 7)} ${n.slice(7)}` : '+' + n;
export const escribir = (n, p) => `https://wa.me/${n}?text=` + encodeURIComponent(p
  ? `Hola, vi en CubaComida: ${p.v}, a ${precio(p)}. ¿Está disponible${p.p.includes(S.prov) ? ` para entregar en ${provincia()}` : ''}?\n${publicacion(p)}`
  : 'Hola, los encontré en CubaComida y quiero hacer una pregunta.');

export const seguir = p => { const s = { ...S.sigo }; if (s[p.id]) delete s[p.id]; else s[p.id] = [D.tiendas[p.t].f, p.e]; poner('sigo', s) };
