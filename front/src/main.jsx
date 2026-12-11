import { render } from 'preact';
import { flushSync } from 'preact/compat';
import { useEffect, useId, useLayoutEffect, useRef, useState } from 'preact/hooks';
import { Dibujo, Icono, tono } from './dibujos.jsx';
import './estilo.css';
import { contarVisitas } from './visitas.js';
import { D, S, muni, municipios, cambio, cargar, conOtraMoneda, dinero, enDolares, escribir, fecha, grupo, hace, dias, juicio, revisado, mide, mon, ofertas, oir, plano, poner, precio, provincia, publicacion, rango, seguir, tamano, tamanos, tasa, telefono, tiposDe, usual, vestir, visibles } from './tienda.js';

// --- Piezas ---
function Foto({ p, grande }) {
  // Si el servicio de imágenes no abre en Cuba, prueba la copia de la propia tienda; si no, el dibujo.
  const [n, sig] = useState(0);
  const directa = p.f?.replace(/^https:\/\/i\d\.wp\.com\//, 'https://').split('?')[0].replace(/(\.\w+)$/, '-300x300$1');
  const u = S.fotos && p.f && [p.f, p.f.includes('.wp.com/') && directa][n];
  return <div class={'foto' + (grande ? ' grande' : '') + (u ? ' real' : '')} style={u ? null : { '--tono': tono(p.g) }}>
    {u ? <img src={u} alt="" loading="lazy" decoding="async" width="300" height="300" onError={() => sig(n + 1)} /> : <Dibujo g={p.g} />}
  </div>;
}
const Sello = ({ j }) => j && <span class={'sello ' + j.c}><Icono n={j.i} />{j.t}</span>;
const Corazon = ({ p }) => <button class="corazon" aria-pressed={!!S.sigo[p.id]} aria-label={`Seguir ${p.v}`} onClick={() => seguir(p)}><Icono n="seguir" lleno={!!S.sigo[p.id]} /></button>;

// Fila que se desliza. En la computadora lleva flechas, porque con el ratón no se ve que se mueve.
function Carril({ n, children }) {
  const r = useRef(), [lado, poner] = useState([false, true]);
  const ver = () => { const e = r.current; e && poner([e.scrollLeft > 4, e.scrollLeft + e.clientWidth < e.scrollWidth - 4]) };
  useEffect(() => { ver(); addEventListener('resize', ver); return () => removeEventListener('resize', ver) }, []);
  const ir = d => r.current.scrollBy({ left: d * r.current.clientWidth * .85, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  return <div class="carril-con">
    <ul class="carril" ref={r} tabindex="0" aria-label={n} onScroll={ver}>{children}</ul>
    {lado[0] && <button class="flecha izq" onClick={() => ir(-1)} aria-label={`Ver anteriores de ${n}`}><Icono n="atras" /></button>}
    {lado[1] && <button class="flecha der" onClick={() => ir(1)} aria-label={`Ver más de ${n}`}><Icono n="sigue" /></button>}
  </div>;
}

const Tarjeta = ({ p, nota }) => <li class="tarjeta">
  <a href={`#/x/${p.t}/${p.i}`}>
    <Foto p={p} />
    <Sello j={juicio(p)} />
    <span class="precio">{precio(p)}</span>{enDolares(p) && <small>{enDolares(p)}</small>}
    <span class="nombre">{p.v}</span>
    {nota && <small class="motivo">{nota}</small>}
    <small>{D.tiendas[p.t].n}</small>
    <small class={dias(D.tiendas[p.t].f) >= 3 ? 'cuando viejo' : 'cuando'}>Precio de {hace(D.tiendas[p.t].f)}</small>
  </a>
  <div class="rapido">{D.tiendas[p.t].c.whatsapp[0] ? <a class="boton si" href={escribir(D.tiendas[p.t].c.whatsapp[0], p)} target="_blank" rel="noopener" aria-label={`Escribir por WhatsApp a ${D.tiendas[p.t].n} sobre ${p.v}`}><Icono n="chat" />Escribir</a>
    : D.tiendas[p.t].c.telefono && <a class="boton si" href={`tel:+${D.tiendas[p.t].c.telefono}`} aria-label={`Llamar a ${D.tiendas[p.t].n}`}><Icono n="tel" />Llamar</a>}
    {publicacion(p) && <a class={D.tiendas[p.t].c.telefono ? 'boton' : 'boton si'} href={publicacion(p)} target="_blank" rel="noopener" aria-label={`Abrir la publicación de ${p.v}`}><Icono n="enlace" />{!D.tiendas[p.t].c.telefono && 'Ver oferta'}</a>}</div>
  {D.tiendas[p.t].c.telefono && <a class="tel" href={`tel:+${D.tiendas[p.t].c.telefono}`}>{telefono(D.tiendas[p.t].c.telefono)}</a>}
  <Corazon p={p} />
</li>;

function Contacto({ t, p }) { // WhatsApp primero: casi todos estos números son de fuera de Cuba
  const { n, b, c, v } = D.tiendas[t], otros = c.whatsapp.slice(1);
  const copiar = async x => { try { await navigator.clipboard.writeText('+' + x); avisar('Número copiado') } catch { avisar('No se pudo copiar. Mantén pulsado el número.') } };
  return <div class="contacto">
    <div class="acciones">{c.whatsapp[0] ? <a class="boton mango" href={escribir(c.whatsapp[0], p)} target="_blank" rel="noopener"><Icono n="chat" />Escribir por WhatsApp</a> : c.telefono && <a class="boton mango" href={`tel:+${c.telefono}`}><Icono n="tel" />Llamar</a>}
      {(p ? publicacion(p) : b) && <a class="boton si" href={p ? publicacion(p) : b} target="_blank" rel="noopener"><Icono n="enlace" />{p ? 'Ver la publicación' : 'Abrir su página'}</a>}{p && <Corazon p={p} />}</div>
    <ul>{c.telefono && <li><Icono n="tel" /><a href={`tel:+${c.telefono}`}>{telefono(c.telefono)}</a><button onClick={() => copiar(c.telefono)}><Icono n="copiar" />Copiar</button></li>}
      {otros.map(x => <li key={x}><Icono n="chat" /><a href={escribir(x, p)} target="_blank" rel="noopener">{telefono(x)}</a><button onClick={() => copiar(x)}><Icono n="copiar" />Copiar</button></li>)}
      {c.correo && <li><Icono n="correo" /><a href={`mailto:${c.correo}`}>{c.correo}</a></li>}</ul>
    {v && <p>{v}</p>}
    {(c.horario || (c.whatsapp[0] && !c.telefono.startsWith('53'))) && <p class="nota">{c.horario && `${c.horario}. `}{(c.whatsapp[0] && !c.telefono.startsWith('53')) && `El número de ${n} es de fuera de Cuba: por WhatsApp no pagas llamada internacional.`}</p>}
  </div>;
}

function Rejilla({ o }) {
  const [n, mas] = useState(24);
  return <><ul class="rejilla">{o.slice(0, n).map(p => <Tarjeta key={p.id} p={p} />)}</ul>
    {o.length > n && <button class="boton ancho" onClick={() => mas(n + 24)}>Ver {Math.min(24, o.length - n)} más de {o.length}</button>}</>;
}

function Barras({ filas }) { // [nombre, euros, enlace, nota]
  const max = Math.max(...filas.map(f => f[1])), min = Math.min(...filas.map(f => f[1]));
  return <ul class="barras">{filas.map(([n, e, h, nota]) => <li key={n}><a href={h}><span>{n}{nota && <small>{nota}</small>}</span><b>{dinero(e)}</b><i class={filas.length > 1 && e === min ? 'gana' : ''} style={{ '--w': e / max }} /></a></li>)}</ul>;
}

function Linea({ pts, m }) {
  const [i, elegir] = useState(pts.length - 1), W = 340, H = 170, f = tasa(m), v = pts.map(p => p[1] * f), top = Math.max(...v) * 1.15;
  const t = pts.map(p => +new Date(p[0] + 'T12:00')), x = k => 14 + (t[k] - t[0]) / (t[t.length - 1] - t[0] || 1) * (W - 28), y = k => 14 + (1 - v[k] / top) * (H - 44);
  const s = Math.min(i, pts.length - 1), mover = e => { const r = e.currentTarget.getBoundingClientRect(), q = (e.clientX - r.left) / r.width * W; elegir(pts.reduce((m, _, k) => Math.abs(x(k) - q) < Math.abs(x(m) - q) ? k : m, 0)) };
  const d = 'M' + pts.map((_, k) => `${x(k)} ${y(k)}`).join('L');
  return <figure class="linea"><figcaption><b>{dinero(pts[s][1], m)}</b> el {fecha(pts[s][0])}</figcaption>
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${dinero(pts[0][1], m)} el ${fecha(pts[0][0])} y ${dinero(pts[pts.length - 1][1], m)} el ${fecha(pts[pts.length - 1][0])}`} onPointerMove={mover} onPointerDown={mover}>
      <path class="relleno" d={`${d}L${x(pts.length - 1)} ${H - 30}L${x(0)} ${H - 30}z`} /><path class="base" d={`M14 ${H - 30}H${W - 14}`} /><path class="traza" d={d} />
      {pts.length < 40 && pts.map((_, k) => <circle key={k} cx={x(k)} cy={y(k)} r="3.5" />)}<circle class="sel" cx={x(s)} cy={y(s)} r="7" />
      <text x="14" y={H - 8}>{fecha(pts[0][0])}</text><text x={W - 14} y={H - 8} text-anchor="end">{fecha(pts[pts.length - 1][0])}</text>
    </svg></figure>;
}

const Vacio = ({ t, children, a = '#/', b = 'Ver los precios de hoy' }) => <div class="vacio"><h1>{t}</h1><p>{children}</p><a class="boton si" href={a}>{b}</a></div>;
const Pago = () => { const id = useId(); return <fieldset class="pago"><legend>¿Con qué vas a pagar?</legend><div class="opciones">{[['CUP', 'CUP'], ['USD', 'Dólares o euros']].map(([k, t]) => <label key={k}><input type="radio" name={id} checked={S.pago === k} onChange={() => poner('pago', k)} /><span>{t}</span></label>)}</div></fieldset> };
const MUNIS = ['Arroyo Naranjo', 'Boyeros', 'Centro Habana', 'Cerro', 'Cotorro', 'Diez de Octubre', 'Guanabacoa', 'La Habana del Este', 'La Habana Vieja', 'La Lisa', 'Marianao', 'Playa', 'Plaza de la Revolución', 'Regla', 'San Miguel del Padrón'];
const Municipio = () => { if (provincia() !== 'La Habana') return null; const n = municipios(); return <label class="campo municipio">¿Vendedores de qué municipio?<select value={S.muni} onChange={e => poner('muni', e.target.value)}><option value="">Todos, también las tiendas en línea</option>{MUNIS.map(m => <option key={m} value={m} disabled={!n[m] && S.muni !== m}>{m}{n[m] ? ` (${n[m]})` : ' (sin ofertas aún)'}</option>)}</select>{muni() && <small>Solo salen vendedores que dicen que están en {muni()}. Las tiendas en línea y los que no dicen dónde están no aparecen.</small>}</label> };
const OtraMoneda = ({ n }) => n > 0 && <button class="boton ancho" onClick={() => poner('pago', S.pago === 'CUP' ? 'USD' : 'CUP')}>{S.pago === 'CUP' ? `Ver ${n.toLocaleString('es-CU')} que se pagan en dólares o euros` : `Ver ${n} que se pagan en CUP`}</button>;
const SinTienda = ({ f = () => true }) => { const n = conOtraMoneda().filter(f).length; return <div class="vacio"><h2>Nada {S.pago === 'CUP' ? 'en CUP' : 'en dólares o euros'} por ahora en {muni() || provincia()}</h2>{muni() ? <><OtraMoneda n={n} /><button class="boton si" onClick={() => poner('muni', '')}>Ver toda La Habana</button></> : n > 0 ? <OtraMoneda n={n} /> : <><p>Prueba otra provincia o marca más tiendas.</p><button class="boton si" onClick={abrirAjustes}>Cambiar provincia o tiendas</button></>}</div> };
const Categorias = () => <ul class="cats">{Object.entries(D.categorias).map(([k, n]) => <li key={k}><a href={`#/c/${k}`} style={{ '--tono': tono(k) }}><Dibujo g={k} /><span>{n}</span></a></li>)}</ul>;

function Comparacion({ k, t = usual(k), solo }) { // barato, promedio y caro de una misma cosa, en el mismo tamaño
  const { o } = t, p = o[0], max = o[o.length - 1].e, T = D.tipos[k].n;
  const filas = o.length > 1 && max > p.e * 1.02 ? [['Más barato', p.e, 'barato'], ...o.length > 2 ? [['Promedio', o.reduce((s, x) => s + x.e, 0) / o.length, 'medio']] : [], ['Más caro', max, 'alto']] : [];
  return <li class="compara">
    {!solo && <a class="cab" href={`#/p/${k}`}><Dibujo g={p.g} /><h3>{T}, {t.n}</h3></a>}
    <p class="nota">{o.length === 1 ? 'Una sola oferta' : `${o.length} ofertas`}{t.v > 1 ? ` de ${t.v} vendedores` : ` de ${D.tiendas[p.t].n}`}, {rango(t)}.</p>
    {o.length === 1 && solo && <p class="nota">Todavía no tenemos con qué compararlo. Cuando haya más ofertas de {t.n}, verás si está caro o barato.</p>}
    {filas.length > 0 && <ul class="tres" style={{ '--pv': S.pago === 'CUP' ? '116px' : '100px' }}>{filas.map(([n, e, c]) => <li key={c} class={c}><span>{n}</span><i><s style={{ '--w': e / max }} /></i><b>{dinero(e)}</b></li>)}</ul>}
    <a class="gana-ya" href={`#/x/${p.id}`}><span><em>{o.length > 1 ? 'El más barato' : 'La única oferta que tenemos'}</em>{p.v}<small>{D.tiendas[p.t].n}</small></span><b><em>Pagas</em>{precio(p)}{enDolares(p) && <small>{enDolares(p)}</small>}</b></a>
    {!solo && ofertas(k).length > 1 && <a class="todos" href={`#/p/${k}`}>{tamanos(k).length > 1 ? 'Ver más ofertas y otros tamaños' : 'Ver más ofertas'}</a>}
  </li>;
}
function Comparaciones({ ks, n = 8 }) {
  const [v, mas] = useState(n);
  return <><ul class="comparas">{ks.slice(0, v).map(k => <Comparacion key={k} k={k} />)}</ul>
    {ks.length > v && <button class="boton ancho" onClick={() => mas(ks.length)}>Ver {ks.length - v} comparaciones más</button>}</>;
}

// --- Pantallas ---
// Una línea por producto: qué es, quién lo vende más barato y cuánto cuesta. Los gráficos, al tocarla.
function Fila({ k }) {
  const t = usual(k), p = t.o[0], j = juicio(p);
  return <li><a href={`#/p/${k}`}><Dibujo g={p.g} /><span class="que"><b>{D.tipos[k].n}, {t.n}</b><small>{t.v > 1 ? `El más barato de ${t.v} vendedores: ` : ''}{D.tiendas[p.t].n}</small></span>
    <span class="cuanto"><b>{precio(p)}</b>{j?.c === 'bien' && <small class="bien">Buen precio</small>}</span><Icono n="sigue" /></a></li>;
}

function Inicio() {
  const todo = visibles(), vistos = new Set();
  if (!todo.length) return <><Pago /><Municipio /><SinTienda /></>;
  const marcados = c => todo.map(p => [juicio(p), p]).filter(([j]) => j?.c === c).sort((a, b) => c === 'bien' ? a[0].x - b[0].x : b[0].x - a[0].x).filter(([, p]) => !vistos.has(p.k + c) && vistos.add(p.k + c)), buenos = marcados('bien'), caros = marcados('caro'), f = revisado();
  const ks = D.basicos.filter(k => ofertas(k).length);
  return <>
    <section class="pizarra"><h1>¿Dónde está más barata la comida hoy?</h1><p>Precios de tiendas online y de grupos de Facebook de {provincia()}, en un solo lugar. Tocas, comparas y le escribes a quien vende.</p><p class="al-dia">Precios revisados {hace(f)}, {fecha(f)}.</p>
      <ul class="atajos">{Object.entries(D.categorias).filter(([g]) => todo.some(p => p.g === g)).map(([g, n]) => <li key={g}><a href={`#/c/${g}`}><Dibujo g={g} /><span>{n}</span></a></li>)}</ul></section>
    <Pago /><Municipio />
    <h2>Lo más barato hoy</h2><ul class="filas">{ks.map(k => <Fila key={k} k={k} />)}</ul>
    <OtraMoneda n={conOtraMoneda().length} />
    {buenos.length > 0 && <><h2>Buenos precios</h2><p>Cuestan menos que lo normal para su tamaño.</p><Carril n="Buenos precios">{buenos.slice(0, 14).map(([j, p]) => <Tarjeta key={p.id} p={p} nota={j.d} />)}</Carril></>}
    {caros.length > 0 && <><h2>Cuidado, están caros</h2><p>Cuestan más que lo normal para su tamaño. Busca otro vendedor.</p><Carril n="Están caros">{caros.slice(0, 14).map(([j, p]) => <Tarjeta key={p.id} p={p} nota={j.d} />)}</Carril></>}
  </>;
}

function Categoria({ g }) {
  const [k, filtrar] = useState(''), [orden, ordenar] = useState(() => tiposDe(g).length ? 'bueno' : 'barato');
  const todo = visibles().filter(p => p.g === g), tipos = Object.keys(D.tipos).filter(t => todo.some(p => p.k === t)), ks = tiposDe(g);
  if (!todo.length) return <><h1>{D.categorias[g]}</h1><Pago /><Municipio /><SinTienda f={p => p.g === g} /></>;
  const f = { barato: (a, b) => a.e - b.e, bueno: (a, b) => (juicio(a)?.x ?? 9) - (juicio(b)?.x ?? 9) || a.e - b.e, caro: (a, b) => b.e - a.e };
  return <><div class="titulo" style={{ '--tono': tono(g) }}><Dibujo g={g} /><div><h1>{D.categorias[g]}</h1><p>{todo.length} productos en {provincia()}</p></div></div><Pago /><Municipio />
    {ks.length > 0 && <><h2>Lo más barato, el promedio y lo más caro</h2><Comparaciones ks={ks} n={6} /></>}
    <h2>Todos los productos</h2>
    {tipos.length > 1 && <div class="chips" role="group" aria-label="Filtrar">{['', ...tipos].map(t => <button key={t} aria-pressed={k === t} onClick={() => filtrar(t)}>{t ? D.tipos[t].n : 'Todo'}</button>)}</div>}
    <label class="orden">Ordenar por <select value={orden} onChange={e => ordenar(e.target.value)}><option value="bueno">Mejor precio para su tamaño</option><option value="barato">Cuesta menos</option><option value="caro">Cuesta más</option></select></label>
    <Rejilla key={k + orden} o={todo.filter(p => !k || p.k === k).sort(f[orden])} /><OtraMoneda n={conOtraMoneda().filter(p => p.g === g).length} /></>;
}

function Tipo({ k }) {
  const T = D.tipos[k], todos = ofertas(k).length ? tamanos(k) : [], [cual, elegir] = useState(null);
  if (!todos.length) return <><h1>{T.n}</h1><Pago /><Municipio /><SinTienda f={p => p.k === k} /></>;
  // Un botón para los seis tamaños más comunes; los demás van juntos, y los sacos y cajas aparte.
  const u = usual(k), comunes = todos.filter(t => !t.grande && t !== u && t.o.length > 1).sort((a, b) => b.v - a.v || b.o.length - a.o.length).slice(0, 5), sueltos = todos.filter(t => !t.grande && t !== u && !comunes.includes(t)), grandes = todos.filter(t => t.grande && t !== u);
  const juntar = (n, x) => x.length ? [{ n, o: x.flatMap(t => t.o).sort((a, b) => a.c - b.c || a.e - b.e), mezcla: true }] : [];
  const botones = [...todos.filter(t => t === u || comunes.includes(t)), ...juntar('Otros tamaños', sueltos), ...juntar('Sacos y cajas', grandes)];
  const t = botones.find(b => b.n === cual) || u, p = t.o[0], c = !t.mezcla && cambio(p);
  const tiendas = t.mezcla ? [] : t.o.filter((x, i) => t.o.findIndex(y => y.t === x.t) === i);
  return <><h1>{T.n}</h1><Pago /><Municipio />{botones.length > 1 && <><p>¿De qué tamaño lo quieres?</p><div class="chips" role="group" aria-label="Tamaño">{botones.map(b => <button key={b.n} aria-pressed={b === t || b.n === t.n} onClick={() => elegir(b.n)}>{b.n}</button>)}</div></>}
    {t.mezcla ? <><h2>{t.n}</h2><p>Van del más pequeño al más grande. Cada uno trae una cantidad distinta: fíjate en cuánto trae antes de comparar.</p></> : <>
      <h2>{T.n}, {t.n}</h2><ul class="comparas una"><Comparacion k={k} t={t} solo /></ul>
      {tiendas.length > 1 && <><h2>¿Quién lo vende más barato?</h2><Barras filas={tiendas.slice(0, 8).map(x => [D.tiendas[x.t].n, x.e, `#/x/${x.id}`, x.v])} /></>}
      {c && <><h2>¿Ha subido o bajado el más barato?</h2><p>{c.t}.</p><Linea key={p.id} pts={linea(p)} m={mon(p)} /></>}
      <h2>Todas las ofertas de {t.n}</h2></>}
    <Rejilla key={t.n} o={t.o} /><OtraMoneda n={conOtraMoneda().filter(p => p.k === k).length} /></>;
}

const linea = p => { const f = D.tiendas[p.t].f; return p.h ? [...p.h.filter(x => x[0] < f), [f, p.e]] : [] };
function Producto({ id }) {
  const p = D.productos.find(p => p.id === id);
  if (!p) return <Vacio t="Ya no está a la venta">La tienda lo quitó o se agotó.</Vacio>;
  const j = juicio(p), c = cambio(p), f = D.tiendas[p.t].f, pts = linea(p), t = tamano(p);
  const otra = t && t.o.find(x => x.t !== p.t), dif = otra && otra.e - p.e;
  return <><div class="ficha"><Foto key={id} p={p} grande /><div>
    <h1>{p.v}</h1><p class="gran">{precio(p)}</p><p class="nota">{enDolares(p) ? `Se paga en euros. ${enDolares(p)}.` : grupo(p) === 'CUP' ? 'Se paga en pesos cubanos.' : 'Se paga en dólares.'}{grupo(p) !== 'CUP' && ' ¿Prefieres CUP o efectivo? Pregúntale al vendedor si lo acepta antes de comprar.'}</p>{p.k && <p class="cuenta">Trae <b>{mide(p)}</b>. Ese es el precio completo.</p>}
    {j && <p class="dictamen"><Sello j={j} /> {j.d}</p>}
    {otra && Math.abs(dif) * tasa(S.pago) >= .01 && <p>En {D.tiendas[otra.t].n}, el más barato de {t.n} cuesta <a href={`#/x/${otra.id}`}>{dinero(Math.abs(dif))} {dif > 0 ? 'más' : 'menos'}</a>.</p>}
    <h2>Contactar a {D.tiendas[p.t].n}</h2><Contacto t={p.t} p={p} />
    <p class="nota">Precio revisado el {fecha(f)}. Llega a {p.p.map(x => D.provincias[x]).join(', ') || 'donde indique la tienda'}.</p></div></div>
    <h2>¿Ha subido o bajado?</h2>{pts.length > 1 ? <><p>{c.t}.</p><Linea key={id} pts={pts} m={mon(p)} /></> : <p>No ha cambiado desde que lo anotamos.</p>}
    {t && t.o.length > 1 && <><h2>Otros de {t.n}, del más barato al más caro</h2><Carril n={`Otros de ${t.n}`}>{t.o.filter(x => x !== p).slice(0, 12).map(x => <Tarjeta key={x.id} p={x} />)}</Carril></>}</>;
}

function Vendedores() {
  return <><h1>Vendedores</h1><p class="nota">Habla directo con quien vende. CubaComida no cobra ni se mete en el trato.</p>
    <ul class="vendedores">{Object.entries(D.tiendas).map(([t, T]) => { return <li key={t}><h2>{T.n}</h2><p>{T.q} productos. Entrega en {T.l.map(i => D.provincias[i]).join(', ')}.</p><Contacto t={t} /><a class="boton ancho" href={`#/v/${t}`}>Ver sus productos</a></li> })}</ul></>;
}
function Vendedor({ t }) {
  const o = D.productos.filter(p => p.t === t).sort((a, b) => (juicio(a)?.x ?? 9) - (juicio(b)?.x ?? 9) || a.e - b.e);
  return <><h1>{D.tiendas[t].n}</h1><Contacto t={t} /><h2>{o.length ? `${o.length} productos en ${provincia()}` : `No entrega en ${provincia()}`}</h2><Rejilla o={o} /></>;
}

function Siguiendo() {
  const o = Object.entries(S.sigo).map(([id, [f, e]]) => [D.productos.find(p => p.id === id), f, e]).filter(x => x[0]);
  if (!o.length) return <Vacio t="Sigue lo que te interesa">Toca el corazón de un producto. Cuando vuelvas, te decimos si subió o bajó.</Vacio>;
  return <><h1>Siguiendo</h1><p class="nota">Se guarda en este teléfono, sin cuenta.</p><ul class="rejilla">{o.map(([p, f, e]) => { const x = Math.round((p.e / e - 1) * 100); return <Tarjeta key={p.id} p={p} nota={x ? `${x < 0 ? 'Bajó' : 'Subió'} ${Math.abs(x)}% desde el ${fecha(f)}` : `Igual que el ${fecha(f)}`} /> })}</ul></>;
}

function Buscar({ q }) {
  const pal = plano(q).split(/\s+/).filter(Boolean), va = p => pal.every(w => p.b.includes(w)), otras = pal.length ? conOtraMoneda().filter(va).length : 0, r = pal.length ? visibles().filter(va).sort((a, b) => (juicio(a)?.x ?? 9) - (juicio(b)?.x ?? 9) || a.e - b.e) : [];
  if (q.trim().length < 2) return <><h1>¿Qué buscas?</h1><Categorias /></>;
  return r.length ? <><h1>{r.length} {r.length === 1 ? 'resultado' : 'resultados'} para «{q.trim()}» {S.pago === 'CUP' ? 'en CUP' : 'en dólares o euros'}</h1><OtraMoneda n={otras} /><Rejilla key={q + S.pago} o={r} /></> : <div class="vacio"><h1>No hay «{q.trim()}» en {provincia()}</h1><p>{otras ? 'Pero sí hay en otra moneda.' : 'Prueba con otra palabra o cambia la provincia.'}</p><OtraMoneda n={otras} /><button class="boton si" onClick={abrirAjustes}>Cambiar provincia o tiendas</button></div>;
}

// --- Ajustes y avisos ---
let abrirAjustes = () => {}, avisar = () => {};
const Opciones = ({ n, v, o, f }) => <fieldset><legend>{n}</legend><div class="opciones">{o.map(([k, t]) => <label key={k}><input type="radio" name={n} checked={v === k} onChange={() => f(k)} /><span>{t}</span></label>)}</div></fieldset>;
const Lugar = () => <label class="campo">¿Dónde se entrega?<select value={S.prov} onChange={async e => { const s = e.target; s.disabled = true; avisar('Buscando precios de esa provincia'); avisar(await poner('prov', +s.value) ? `Precios de ${provincia()}` : 'Sin conexión: no se pudo cambiar la provincia'); s.disabled = false; s.value = S.prov }}>{D.provincias.map((p, i) => <option key={i} value={i}>{p}{Object.values(D.tiendas).some(t => t.l.includes(i)) ? '' : ' (sin tiendas aún)'}</option>)}</select></label>;
const Tiendas = () => <fieldset><legend>Tiendas</legend>{Object.entries(D.tiendas).map(([k, t]) => <label class="check" key={k}><input type="checkbox" checked={!S.fuera.includes(k)} onChange={e => poner('fuera', e.target.checked ? S.fuera.filter(x => x !== k) : [...S.fuera, k])} />{t.n}</label>)}</fieldset>;
function Ajustes() {
  const r = useRef();
  abrirAjustes = () => r.current.showModal();
  return <dialog ref={r} aria-labelledby="ta" onClick={e => e.target === r.current && r.current.close()}><div>
    <div class="cabeza"><h2 id="ta">Ajustes</h2><button class="redondo" aria-label="Cerrar" onClick={() => r.current.close()}><Icono n="cerrar" /></button></div>
    <Lugar /><Pago /><Municipio /><Tiendas />
    <Opciones n="Tema" v={S.tema} f={v => poner('tema', v)} o={[['auto', 'Automático'], ['claro', 'Claro'], ['oscuro', 'Oscuro']]} />
    <label class="check"><input type="checkbox" checked={!S.fotos} onChange={e => poner('fotos', !e.target.checked)} />Ahorrar datos: no cargar fotos</label>
    <p class="nota">¿Se fue la luz? El tema oscuro gasta menos batería en muchos teléfonos, y lo último que viste sigue aquí sin conexión.</p></div></dialog>;
}
function Aviso() {
  const [a, ver] = useState(null), t = useRef();
  avisar = m => { clearTimeout(t.current); ver(m); t.current = setTimeout(() => ver(null), 3000) };
  return <div class="brindis" role="status">{a && <p>{a}</p>}</div>;
}

// --- Marco ---
const ruta = () => location.hash.split('/').slice(1).map(x => { try { return decodeURIComponent(x) } catch { return x } });
function App() {
  const [, otra] = useState(0), [r, ir] = useState(ruta), [q, escribir] = useState(''), main = useRef(), primera = useRef(true);
  useEffect(() => oir(() => otra(n => n + 1)), []);
  useEffect(() => {
    const f = () => { const fin = () => flushSync(() => ir(ruta())); document.startViewTransition && !matchMedia('(prefers-reduced-motion:reduce)').matches ? document.startViewTransition(fin) : fin() };
    addEventListener('hashchange', f); return () => removeEventListener('hashchange', f);
  }, []);
  const clave = r.join('/');
  useLayoutEffect(() => { if (primera.current) { primera.current = false; return } if (r[0] !== 'buscar') { scrollTo(0, 0); main.current.focus({ preventScroll: true }) } }, [clave]);
  const [v = '', a, b] = r, aqui = x => v === x ? 'page' : null;
  const dias = Math.floor((Date.now() - Math.max(...Object.values(D.tiendas).map(t => +new Date(t.f + 'T12:00')))) / 864e5);
  const pantalla = v === 'c' && D.categorias[a] ? <Categoria key={a} g={a} /> : v === 'p' && D.tipos[a] ? <Tipo key={a} k={a} /> : v === 'x' ? <Producto id={a + '/' + b} /> : v === 'categorias' ? <><h1>Categorías</h1><Categorias /></> : v === 'vendedores' ? <Vendedores /> : v === 'v' && D.tiendas[a] ? <Vendedor key={a} t={a} /> : v === 'siguiendo' ? <Siguiendo /> : v === 'buscar' ? <Buscar q={q} /> : <Inicio />;
  const Menu = [['', 'baja', 'Más barato'], ['categorias', 'categorias', 'Categorías'], ['vendedores', 'vendedores', 'Vendedores'], ['siguiendo', 'seguir', 'Siguiendo']];
  return <>
    <header><div class="barra">
      {v && !Menu.some(m => m[0] === v) && v !== 'buscar' ? <button class="redondo volver" aria-label="Volver" onClick={() => history.length > 1 ? history.back() : location.hash = '#/'}><Icono n="atras" /></button> : null}
      <a class="marca" href="#/">CubaComida</a>
      <button class="lugar" onClick={() => abrirAjustes()}><Icono n="lugar" />{provincia()}</button>
      <button class="redondo" aria-label="Ajustes" onClick={() => abrirAjustes()}><Icono n="ajustes" /></button>
      <label class="busca"><Icono n="buscar" /><input type="search" placeholder="Busca arroz, pollo, café" aria-label="Buscar un producto" autocomplete="off" value={q} onInput={e => { escribir(e.target.value); if (v !== 'buscar') location.hash = '#/buscar' }} /></label>
    </div></header>
    {dias >= 2 && <p class="viejo" role="status">Estos precios son de hace {dias} días. Conéctate para ver los de hoy.</p>}
    <div class="marco">
      <aside aria-label="Categorías y filtros"><nav><ul>{Object.entries(D.categorias).map(([k, t]) => <li key={k}><a href={`#/c/${k}`} style={{ '--tono': tono(k) }} aria-current={v === 'c' && a === k ? 'page' : null}><Dibujo g={k} />{t}</a></li>)}</ul></nav><Lugar /><Tiendas /></aside>
      <main ref={main} tabindex="-1">{pantalla}<footer><p>Cada precio es lo que pagas por el paquete completo, sin el envío, y en la moneda que pide el vendedor. Lo que se paga en CUP se compara aparte. Entre euros y dólares usamos 1 EUR = {D.tasas.usd_por_eur.toFixed(2)} USD.</p><p>CubaComida reúne y compara precios. El trato es directo entre tú y quien vende. Contamos las visitas sin cookies y sin saber quién eres.</p></footer></main>
    </div>
    <nav class="abajo" aria-label="Principal"><ul>{Menu.map(([h, i, t]) => <li key={h}><a href={'#/' + h} aria-current={aqui(h)}><Icono n={i} lleno={aqui(h) && (i === 'inicio' || i === 'seguir')} />{t}</a></li>)}</ul></nav>
    <Aviso /><Ajustes />
  </>;
}

vestir();
const raiz = document.getElementById('app');
cargar().then(() => { raiz.textContent = ''; render(<App />, raiz); contarVisitas(() => location.hash.startsWith('#/buscar') ? 'Buscar' : document.querySelector('main h1')?.textContent || 'CubaComida', t => D.tiendas[t]?.n || 'Otro'); if (!document.getElementById('datos') && 'serviceWorker' in navigator && import.meta.env.PROD) navigator.serviceWorker.register('sw.js').then(() => navigator.serviceWorker.ready).then(async () => { const u = `datos-${S.prov}.json`; await caches.match(u) || setTimeout(fetch, 1500, u) }).catch(() => {}) }) // guarda los precios para verlos sin conexión
 
  .catch(e => { console.error(e); raiz.innerHTML = '<div class="vacio"><h1>No pudimos cargar los precios</h1><p>Revisa la conexión y recarga la página.</p></div>' });
