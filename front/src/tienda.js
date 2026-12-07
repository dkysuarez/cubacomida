// Datos, preferencias del teléfono y cálculos. Sin nada de pantalla.
const leer = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d } catch { return d } };
const oyentes = new Set();
export const oir = f => { oyentes.add(f); return () => oyentes.delete(f) };
export let D = null;
export const S = {
  prov: leer('prov', 2), mon: leer('mon', 'USD'), fuera: leer('fuera', []), tema: leer('tema', 'auto'), fotos: leer('fotos', true),
  jaba: leer('jaba', {}), sigo: leer('sigo', {}),
};
export const poner = (k, v) => { S[k] = v; try { localStorage.setItem(k, JSON.stringify(v)) } catch {} if (k === 'tema') vestir(); limpiarMemoria(); oyentes.forEach(f => f()) };

export const vestir = () => {
  const o = S.tema === 'oscuro' || (S.tema === 'auto' && matchMedia('(prefers-color-scheme:dark)').matches);
  document.documentElement.dataset.tema = o ? 'oscuro' : 'claro';
  document.querySelector('meta[name=theme-color]').content = o ? '#0d1a16' : '#0c5a43';
};
matchMedia('(prefers-color-scheme:dark)').addEventListener('change', vestir);

export async function cargar() {
  const inc = document.getElementById('datos');
  if (inc) D = JSON.parse(inc.textContent);
  else { const r = await fetch('datos.json'); if (!r.ok) throw new Error(r.status); D = await r.json() }
  for (const p of D.productos) { p.id = p.t + '/' + p.i; p.v = bonito(p.n); p.b = plano(p.n) }
  for (const k in S.jaba) if (!D.tipos[k] && !D.productos.some(p => p.id === k)) delete S.jaba[k];
}

export const plano = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
// Las tiendas gritan en mayúsculas; aquí se leen normales.
const bonito = n => n.replace(/[⭐❤️💛]/gu, '').replace(/[A-ZÁÉÍÓÚÑÜ´]{2,}/g, (w, i) =>
  i && /^(DE|DEL|CON|SIN|EN|Y|LA|EL|LOS|LAS|PARA|POR|KG|GR|ML|LB|LBS|CL|OZ|UND|UNDS|NI|AL)$/.test(w) ? w.toLowerCase() : w === 'MDM' ? w : w[0] + w.slice(1).toLowerCase()).replace(/\s+/g, ' ').trim();

export const UN = { lb: 'libra', l: 'litro', ud: 'huevo', rollo: 'rollo' };
export const un = k => UN[D.tipos[k].u];
export const cant = (k, n) => `${+n.toFixed(2)} ${{ lb: 'lb', l: n === 1 ? 'litro' : 'litros', ud: 'huevos', rollo: 'rollos' }[D.tipos[k].u]}`;
export const tasa = () => S.mon === 'CUP' ? D.tasas.cup_por_eur : S.mon === 'USD' ? D.tasas.usd_por_eur : 1;
export const dinero = e => { const v = e * tasa(); return S.mon === 'CUP' ? Math.round(v).toLocaleString('es-CU') + ' CUP' : S.mon === 'USD' ? '$' + v.toFixed(2) : v.toFixed(2) + ' €' };
export const fecha = f => new Date(f + 'T12:00').toLocaleDateString('es', { day: 'numeric', month: 'long' });
export const provincia = () => D.provincias[S.prov];
export const por = p => p.e / p.c;

let mem = {};
const limpiarMemoria = () => { mem = {} };
const recordar = (k, f) => mem[k] ??= f();
export const visibles = () => recordar('v', () => D.productos.filter(p => p.p.includes(S.prov) && !S.fuera.includes(p.t)));
export const ofertas = k => recordar('o' + k, () => visibles().filter(p => p.k === k).sort((a, b) => por(a) - por(b)));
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
  for (const [f, ti, m] of D.serie[k] || []) if (t.has(ti)) d[f] = Math.min(d[f] ?? Infinity, m);
  return Object.entries(d).sort();
};
const CANASTA = ['arroz', 'frijol', 'azucar', 'aceite', 'huevo', 'pollo', 'espagueti'];
export const canasta = () => recordar('c', () => {
  const ks = CANASTA.filter(k => ofertas(k).length), dias = {};
  ks.forEach(k => minimos(k).forEach(([f, m]) => (dias[f] ??= []).push(m * D.tipos[k].q)));
  return { ks, falta: CANASTA.length - ks.length, total: ks.reduce((s, k) => s + mejor(k, null, D.tipos[k].q).e, 0), pts: Object.entries(dias).filter(([, v]) => v.length === ks.length).map(([f, v]) => [f, v.reduce((a, b) => a + b)]).sort() };
});

// --- Jaba: cosas en general ("arroz") o un producto exacto ("tienda/id") ---
export const enJaba = () => Object.keys(S.jaba).length;
export const paso = k => !D.tipos[k] ? 1 : Math.min({ lb: 1, l: 1, ud: 6, rollo: 4 }[D.tipos[k].u], D.tipos[k].q);
export const echar = (k, n) => { const j = { ...S.jaba }, v = +((j[k] || 0) + n).toFixed(2); if (v > 0) j[k] = v; else delete j[k]; poner('jaba', j) };
export const nombre = k => D.tipos[k]?.n || D.productos.find(p => p.id === k)?.v;
export const mejor = (k, t, q = S.jaba[k]) => {
  // Paquetes enteros. El margen hace que 4 lb y 2 kg cuenten como lo mismo.
  const o = D.tipos[k] ? ofertas(k).map(p => { const n = Math.max(1, Math.ceil(q / p.c - .03)); return { p, n, e: n * p.e } })
    : visibles().filter(p => p.id === k).map(p => ({ p, n: q, e: q * p.e }));
  return o.filter(x => !t || x.p.t === t).sort((a, b) => a.e - b.e)[0];
};
export function cuentas() {
  const ks = Object.keys(S.jaba), sumar = t => { const r = ks.map(k => [k, mejor(k, t)]); return { t, si: r.filter(x => x[1]), no: r.filter(x => !x[1]).map(x => nombre(x[0])), e: r.reduce((s, x) => s + (x[1]?.e || 0), 0) } };
  return { porT: Object.keys(D.tiendas).map(sumar).filter(x => x.si.length).sort((a, b) => a.no.length - b.no.length || a.e - b.e), mix: sumar() };
}
export const mensaje = m => `Mi compra en CubaComida (${provincia()}):\n` + m.si.map(([, x]) => `${x.n} x ${x.p.v}, ${D.tiendas[x.p.t].n}: ${dinero(x.e)}\n${D.tiendas[x.p.t].b + x.p.u}`).join('\n') + `\nTotal sin envío: ${dinero(m.e)}`;

export const seguir = p => { const s = { ...S.sigo }; if (s[p.id]) delete s[p.id]; else s[p.id] = [D.tiendas[p.t].f, p.e]; poner('sigo', s) };
