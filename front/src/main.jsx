import { render } from 'preact';
import { flushSync } from 'preact/compat';
import { useEffect, useLayoutEffect, useRef, useState } from 'preact/hooks';
import { Dibujo, Icono, tono } from './dibujos.jsx';
import './estilo.css';
import { D, S, canasta, cambio, cant, cargar, cuentas, dinero, echar, enJaba, fecha, juicio, mejor, mensaje, minimos, nombre, ofertas, oir, paso, plano, poner, por, provincia, seguir, tasa, un, vestir, visibles } from './tienda.js';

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

const Tarjeta = ({ p, nota }) => <li class="tarjeta">
  <a href={`#/x/${p.t}/${p.i}`}>
    <Foto p={p} />
    <Sello j={juicio(p)} />
    <span class="precio">{dinero(p.e)}</span>
    <span class="nombre">{p.v}</span>
    <small>{nota || (p.k ? `${dinero(por(p))} por ${un(p.k)}` : D.tiendas[p.t].n)}</small>
    {(nota || p.k) && <small>{D.tiendas[p.t].n}</small>}
  </a>
  <Corazon p={p} />
</li>;

function Rejilla({ o }) {
  const [n, mas] = useState(24);
  return <><ul class="rejilla">{o.slice(0, n).map(p => <Tarjeta key={p.id} p={p} />)}</ul>
    {o.length > n && <button class="boton ancho" onClick={() => mas(n + 24)}>Ver {Math.min(24, o.length - n)} más de {o.length}</button>}</>;
}

function Barras({ filas }) { // [nombre, euros, enlace, nota]
  const max = Math.max(...filas.map(f => f[1])), min = Math.min(...filas.map(f => f[1]));
  return <ul class="barras">{filas.map(([n, e, h, nota]) => <li key={n}><a href={h}><span>{n}{nota && <small>{nota}</small>}</span><b>{dinero(e)}</b><i class={filas.length > 1 && e === min ? 'gana' : ''} style={{ '--w': e / max }} /></a></li>)}</ul>;
}

function Linea({ pts }) {
  const [i, elegir] = useState(pts.length - 1), W = 340, H = 170, f = tasa(), v = pts.map(p => p[1] * f), top = Math.max(...v) * 1.15;
  const t = pts.map(p => +new Date(p[0] + 'T12:00')), x = k => 14 + (t[k] - t[0]) / (t[t.length - 1] - t[0] || 1) * (W - 28), y = k => 14 + (1 - v[k] / top) * (H - 44);
  const s = Math.min(i, pts.length - 1), mover = e => { const r = e.currentTarget.getBoundingClientRect(), q = (e.clientX - r.left) / r.width * W; elegir(pts.reduce((m, _, k) => Math.abs(x(k) - q) < Math.abs(x(m) - q) ? k : m, 0)) };
  const d = 'M' + pts.map((_, k) => `${x(k)} ${y(k)}`).join('L');
  return <figure class="linea"><figcaption><b>{dinero(pts[s][1])}</b> el {fecha(pts[s][0])}</figcaption>
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${dinero(pts[0][1])} el ${fecha(pts[0][0])} y ${dinero(pts[pts.length - 1][1])} el ${fecha(pts[pts.length - 1][0])}`} onPointerMove={mover} onPointerDown={mover}>
      <path class="relleno" d={`${d}L${x(pts.length - 1)} ${H - 30}L${x(0)} ${H - 30}z`} /><path class="base" d={`M14 ${H - 30}H${W - 14}`} /><path class="traza" d={d} />
      {pts.length < 40 && pts.map((_, k) => <circle key={k} cx={x(k)} cy={y(k)} r="3.5" />)}<circle class="sel" cx={x(s)} cy={y(s)} r="7" />
      <text x="14" y={H - 8}>{fecha(pts[0][0])}</text><text x={W - 14} y={H - 8} text-anchor="end">{fecha(pts[pts.length - 1][0])}</text>
    </svg></figure>;
}

const Vacio = ({ t, children, a = '#/', b = 'Ver los precios de hoy' }) => <div class="vacio"><h1>{t}</h1><p>{children}</p><a class="boton si" href={a}>{b}</a></div>;
const SinTienda = () => <div class="vacio"><h2>Nada por ahora en {provincia()}</h2><p>Las tiendas que elegiste no entregan esto ahí. Prueba otra provincia o marca más tiendas.</p><button class="boton si" onClick={abrirAjustes}>Cambiar provincia o tiendas</button></div>;
const Categorias = () => <ul class="cats">{Object.entries(D.categorias).map(([k, n]) => <li key={k}><a href={`#/c/${k}`} style={{ '--tono': tono(k) }}><Dibujo g={k} /><span>{n}</span></a></li>)}</ul>;

// --- Pantallas ---
function Inicio() {
  const c = canasta(), vistos = new Set();
  const buenos = visibles().map(p => [juicio(p), p]).filter(([j]) => j?.c === 'bien').sort((a, b) => a[0].x - b[0].x).filter(([, p]) => !vistos.has(p.k) && vistos.add(p.k)).map(x => x[1]);
  if (!visibles().length) return <SinTienda />;
  const [a, b] = [c.pts[0], c.pts[c.pts.length - 1]], x = c.pts.length > 1 ? Math.round((b[1] / a[1] - 1) * 100) : null;
  return <>
    <section class="pizarra">
      <div><h1>La comida básica hoy sale en</h1><p class="total">{dinero(c.total)}</p>
        <p>{x == null ? `Comprando cada cosa donde sale mejor en ${provincia()}.` : x ? `${x < 0 ? 'Bajó' : 'Subió'} ${Math.abs(x)}% desde el ${fecha(a[0])}.` : `Cuesta lo mismo que el ${fecha(a[0])}.`} Sin contar el envío.</p>
        <button class="boton mango" onClick={() => { poner('jaba', { ...Object.fromEntries(c.ks.map(k => [k, D.tipos[k].q])), ...S.jaba }); location.hash = '#/jaba' }}>Echar todo a la jaba</button></div>
      <ul>{c.ks.map(k => <li key={k}><a href={`#/p/${k}`}><span>{D.tipos[k].n}</span><i>{cant(k, D.tipos[k].q)}</i><b>{dinero(mejor(k, null, D.tipos[k].q).e)}</b></a></li>)}</ul>
    </section>
    <h2>Buenos precios de hoy</h2><ul class="carril" tabindex="0" aria-label="Buenos precios de hoy">{buenos.slice(0, 14).map(p => <Tarjeta key={p.id} p={p} />)}</ul>
    <h2>¿Qué buscas?</h2><Categorias />
    <h2>Lo más barato de cada cosa</h2><p class="nota">El precio es por libra, litro o unidad, para que compares parejo.</p>
    <ul class="basicos">{D.basicos.filter(k => ofertas(k).length).map(k => { const p = ofertas(k)[0]; return <li key={k}><a href={`#/p/${k}`}><Foto p={p} /><span>{D.tipos[k].n}<small>{D.tiendas[p.t].n}</small></span><b>{dinero(por(p))}<small>{un(k)}</small></b></a></li> })}</ul>
  </>;
}

function Categoria({ g }) {
  const [k, filtrar] = useState(''), [orden, ordenar] = useState('bueno');
  const todo = visibles().filter(p => p.g === g), tipos = Object.keys(D.tipos).filter(t => todo.some(p => p.k === t));
  if (!todo.length) return <><h1>{D.categorias[g]}</h1><SinTienda /></>;
  const f = { bueno: (a, b) => (juicio(a)?.x ?? 9) - (juicio(b)?.x ?? 9) || a.e - b.e, barato: (a, b) => a.e - b.e, caro: (a, b) => b.e - a.e };
  const lbs = tipos.filter(t => D.tipos[t].u === 'lb').map(t => { const p = todo.filter(x => x.k === t).sort((a, b) => por(a) - por(b))[0]; return [D.tipos[t].n, por(p), `#/p/${t}`, D.tiendas[p.t].n] }).sort((a, b) => a[1] - b[1]);
  return <><div class="titulo" style={{ '--tono': tono(g) }}><Dibujo g={g} /><div><h1>{D.categorias[g]}</h1><p>{todo.length} productos en {provincia()}</p></div></div>
    {lbs.length > 1 && <><h2>¿Qué sale más barato por libra?</h2><Barras filas={lbs} /></>}
    <h2>Productos</h2>
    {tipos.length > 1 && <div class="chips" role="group" aria-label="Filtrar">{['', ...tipos].map(t => <button key={t} aria-pressed={k === t} onClick={() => filtrar(t)}>{t ? D.tipos[t].n : 'Todo'}</button>)}</div>}
    <label class="orden">Ordenar por <select value={orden} onChange={e => ordenar(e.target.value)}><option value="bueno">Mejor precio primero</option><option value="barato">Cuesta menos</option><option value="caro">Cuesta más</option></select></label>
    <Rejilla key={k + orden} o={todo.filter(p => !k || p.k === k).sort(f[orden])} /></>;
}

function Tipo({ k }) {
  const o = ofertas(k), T = D.tipos[k], pts = minimos(k);
  if (!o.length) return <><h1>{T.n}</h1><SinTienda /></>;
  const tiendas = Object.keys(D.tiendas).map(t => o.find(p => p.t === t)).filter(Boolean).sort((a, b) => por(a) - por(b));
  const x = pts.length > 1 && Math.round((pts[pts.length - 1][1] / pts[0][1] - 1) * 100);
  return <><h1>{T.n}</h1><p class="gran">{dinero(por(o[0]))} <small>por {un(k)}, lo más barato en {provincia()}</small></p>
    <Echar k={k} n={T.q} t={`Echar ${cant(k, T.q)} a la jaba`} />
    <h2>¿En qué tienda sale mejor?</h2>{tiendas.length > 1 ? <><p>En {D.tiendas[tiendas[0].t].n} te ahorras {dinero(por(tiendas[1]) - por(tiendas[0]))} por {un(k)}.</p><Barras filas={tiendas.map(p => [D.tiendas[p.t].n, por(p), `#/x/${p.id}`, p.v])} /></> : <p>Por ahora solo lo vende {D.tiendas[o[0].t].n}.</p>}
    <h2>¿Ha subido o bajado?</h2>{pts.length > 1 ? <><p>{x ? `${x < 0 ? 'Bajó' : 'Subió'} ${Math.abs(x)}% desde el ${fecha(pts[0][0])}.` : `Cuesta lo mismo que el ${fecha(pts[0][0])}.`}</p><Linea pts={pts} /></> : <p>Empezamos a anotarlo el {fecha(pts[0]?.[0] || D.hoy)}. Vuelve mañana para ver si cambió.</p>}
    <h2>Todas las opciones</h2><Rejilla o={o} /></>;
}

function Producto({ id }) {
  const p = D.productos.find(p => p.id === id);
  if (!p) return <Vacio t="Ya no está a la venta">La tienda lo quitó o se agotó.</Vacio>;
  const j = juicio(p), c = cambio(p), f = D.tiendas[p.t].f, pts = p.h ? [...p.h.filter(x => x[0] < f), [f, p.e]] : [];
  const otra = p.k && ofertas(p.k).find(x => x.t !== p.t), dif = otra && por(otra) - por(p);
  return <><div class="ficha"><Foto key={id} p={p} grande /><div>
    <h1>{p.v}</h1><p class="gran">{dinero(p.e)} {p.k && <small>{dinero(por(p))} por {un(p.k)}</small>}</p>
    {j && <p class="dictamen"><Sello j={j} /> {j.d}</p>}
    {otra && Math.abs(dif) * tasa() >= .01 && <p>En {D.tiendas[otra.t].n}, lo más barato sale en <a href={`#/x/${otra.id}`}>{dinero(Math.abs(dif))} {dif > 0 ? 'más' : 'menos'} por {un(p.k)}</a>.</p>}
    <div class="acciones"><a class="boton si" href={D.tiendas[p.t].b + p.u} target="_blank" rel="noopener">Ver en {D.tiendas[p.t].n}</a><Echar k={p.id} n={1} t="Echar a la jaba" /><Corazon p={p} /></div>
    <p class="nota">Precio revisado el {fecha(f)}. Llega a {p.p.map(x => D.provincias[x]).join(', ') || 'donde indique la tienda'}.</p></div></div>
    <h2>¿Ha subido o bajado?</h2>{pts.length > 1 ? <><p>{c.t}.</p><Linea key={id} pts={pts} /></> : <p>No ha cambiado desde que lo anotamos.</p>}
    {p.k && ofertas(p.k).length > 1 && <><h2>Parecidos, del más barato al más caro</h2><ul class="carril" tabindex="0" aria-label="Productos parecidos">{ofertas(p.k).filter(x => x !== p).slice(0, 12).map(x => <Tarjeta key={x.id} p={x} />)}</ul></>}</>;
}

function Echar({ k, n, t }) {
  const [ya, si] = useState(false);
  return <button class={'boton mango' + (ya ? ' salto' : '')} onAnimationEnd={() => si(false)} onClick={() => { echar(k, n); si(true); avisar(`${nombre(k)}: en la jaba`) }}><Icono n="jaba" />{t}</button>;
}

function Jaba() {
  const ks = Object.keys(S.jaba);
  if (!ks.length) return <Vacio t="Tu jaba está vacía">Echa lo que necesitas y te decimos cuánto cuesta en cada tienda.</Vacio>;
  const { porT, mix } = cuentas(), usadas = new Set(mix.si.map(x => x[1].p.t)).size, lo = porT.filter(x => !x.no.length), falta = x => x.no.length ? `Le falta: ${x.no.join(', ')}` : 'Lo tiene todo';
  return <><h1>Tu jaba</h1><ul class="jaba">{ks.map(k => { const m = mix.si.find(x => x[0] === k)?.[1]; return <li key={k}>{m ? <Foto p={m.p} key={m.p.id} /> : <i />}<span>{nombre(k)}<small>{m ? (D.tipos[k] ? `${m.n} x ${m.p.v}` : D.tiendas[m.p.t].n) : `No llega a ${provincia()}`}</small></span><div class="cuenta"><button aria-label={`Menos ${nombre(k)}`} onClick={() => echar(k, -paso(k))}>−</button><output>{D.tipos[k] ? cant(k, S.jaba[k]) : S.jaba[k]}</output><button aria-label={`Más ${nombre(k)}`} onClick={() => echar(k, paso(k))}>+</button></div></li> })}</ul>
    <h2>¿Dónde te conviene comprar?</h2>
    {lo.length > 1 && <p>Comprando todo en {D.tiendas[lo[0].t].n} te ahorras {dinero(lo[1].e - lo[0].e)}.</p>}
    <ul class="totales">{porT.map(x => <li key={x.t}><span>Solo en {D.tiendas[x.t].n}<small>{falta(x)}</small></span><b>{dinero(x.e)}</b></li>)}{usadas > 1 && <li><span>Cada cosa donde sale mejor<small>{usadas} pedidos. {mix.no.length ? falta(mix) : ''}</small></span><b>{dinero(mix.e)}</b></li>}</ul>
    <p class="nota">Contamos paquetes enteros. Mira el envío en la tienda antes de pagar.</p>
    <div class="acciones">{mix.si.length > 0 && <a class="boton si" target="_blank" rel="noopener" href={`https://wa.me/?text=${encodeURIComponent(mensaje(mix))}`}>Mandar la lista por WhatsApp</a>}<button class="boton" onClick={() => { const v = S.jaba; poner('jaba', {}); avisar('Jaba vacía', () => poner('jaba', v)) }}>Vaciar</button></div></>;
}

function Siguiendo() {
  const o = Object.entries(S.sigo).map(([id, [f, e]]) => [D.productos.find(p => p.id === id), f, e]).filter(x => x[0]);
  if (!o.length) return <Vacio t="Sigue lo que te interesa">Toca el corazón de un producto. Cuando vuelvas, te decimos si subió o bajó.</Vacio>;
  return <><h1>Siguiendo</h1><p class="nota">Se guarda en este teléfono, sin cuenta.</p><ul class="rejilla">{o.map(([p, f, e]) => { const x = Math.round((p.e / e - 1) * 100); return <Tarjeta key={p.id} p={p} nota={x ? `${x < 0 ? 'Bajó' : 'Subió'} ${Math.abs(x)}% desde el ${fecha(f)}` : `Igual que el ${fecha(f)}`} /> })}</ul></>;
}

function Buscar({ q }) {
  const pal = plano(q).split(/\s+/).filter(Boolean), r = pal.length ? visibles().filter(p => pal.every(w => p.b.includes(w))).sort((a, b) => (juicio(a)?.x ?? 9) - (juicio(b)?.x ?? 9) || a.e - b.e) : [];
  if (q.trim().length < 2) return <><h1>¿Qué buscas?</h1><Categorias /></>;
  return r.length ? <><h1>{r.length} {r.length === 1 ? 'resultado' : 'resultados'} para «{q.trim()}»</h1><Rejilla key={q} o={r} /></> : <div class="vacio"><h1>No hay «{q.trim()}» en {provincia()}</h1><p>Prueba con otra palabra o cambia la provincia.</p><button class="boton si" onClick={abrirAjustes}>Cambiar provincia o tiendas</button></div>;
}

// --- Ajustes y avisos ---
let abrirAjustes = () => {}, avisar = () => {};
const Opciones = ({ n, v, o, f }) => <fieldset><legend>{n}</legend><div class="opciones">{o.map(([k, t]) => <label key={k}><input type="radio" name={n} checked={v === k} onChange={() => f(k)} /><span>{t}</span></label>)}</div></fieldset>;
const Lugar = () => <label class="campo">¿Dónde se entrega?<select value={S.prov} onChange={e => poner('prov', +e.target.value)}>{D.provincias.map((p, i) => <option key={i} value={i}>{p}{D.productos.some(x => x.p.includes(i)) ? '' : ' (sin tiendas aún)'}</option>)}</select></label>;
const Tiendas = () => <fieldset><legend>Tiendas</legend>{Object.entries(D.tiendas).map(([k, t]) => <label class="check" key={k}><input type="checkbox" checked={!S.fuera.includes(k)} onChange={e => poner('fuera', e.target.checked ? S.fuera.filter(x => x !== k) : [...S.fuera, k])} />{t.n}</label>)}</fieldset>;
function Ajustes() {
  const r = useRef();
  abrirAjustes = () => r.current.showModal();
  return <dialog ref={r} aria-labelledby="ta" onClick={e => e.target === r.current && r.current.close()}><div>
    <div class="cabeza"><h2 id="ta">Ajustes</h2><button class="redondo" aria-label="Cerrar" onClick={() => r.current.close()}><Icono n="cerrar" /></button></div>
    <Lugar /><Opciones n="Moneda" v={S.mon} f={v => poner('mon', v)} o={[['USD', 'USD'], ['EUR', 'EUR'], ['CUP', 'CUP']]} /><Tiendas />
    <Opciones n="Tema" v={S.tema} f={v => poner('tema', v)} o={[['auto', 'Automático'], ['claro', 'Claro'], ['oscuro', 'Oscuro']]} />
    <label class="check"><input type="checkbox" checked={!S.fotos} onChange={e => poner('fotos', !e.target.checked)} />Ahorrar datos: no cargar fotos</label>
    <p class="nota">¿Se fue la luz? El tema oscuro gasta menos batería en muchos teléfonos, y lo último que viste sigue aquí sin conexión.</p></div></dialog>;
}
function Aviso() {
  const [a, ver] = useState(null), t = useRef();
  avisar = (m, deshacer) => { clearTimeout(t.current); ver({ m, deshacer }); t.current = setTimeout(() => ver(null), 4000) };
  return <div class="brindis" role="status">{a && <p key={a.m}>{a.m}{a.deshacer ? <button onClick={() => { a.deshacer(); ver(null) }}>Deshacer</button> : <a href="#/jaba" onClick={() => ver(null)}>Ver jaba</a>}</p>}</div>;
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
  const [v = '', a, b] = r, n = enJaba(), aqui = x => v === x ? 'page' : null;
  const dias = Math.floor((Date.now() - Math.max(...Object.values(D.tiendas).map(t => +new Date(t.f + 'T12:00')))) / 864e5);
  const pantalla = v === 'c' && D.categorias[a] ? <Categoria key={a} g={a} /> : v === 'p' && D.tipos[a] ? <Tipo key={a} k={a} /> : v === 'x' ? <Producto id={a + '/' + b} /> : v === 'categorias' ? <><h1>Categorías</h1><Categorias /></> : v === 'jaba' ? <Jaba /> : v === 'siguiendo' ? <Siguiendo /> : v === 'buscar' ? <Buscar q={q} /> : <Inicio />;
  const Menu = [['', 'inicio', 'Inicio'], ['categorias', 'categorias', 'Categorías'], ['jaba', 'jaba', 'Jaba'], ['siguiendo', 'seguir', 'Siguiendo']];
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
      <main ref={main} tabindex="-1">{pantalla}<footer><p>Las tiendas cobran en euros. Usamos 1 € = ${D.tasas.usd_por_eur.toFixed(2)} y 1 € = {D.tasas.cup_por_eur} CUP en el mercado informal ({fecha(D.tasas.fecha_cup)}).</p><p>CubaComida compara precios. La compra la haces directo en la tienda.</p></footer></main>
    </div>
    <nav class="abajo" aria-label="Principal"><ul>{Menu.map(([h, i, t]) => <li key={h}><a href={'#/' + h} aria-current={aqui(h)}><Icono n={i} lleno={aqui(h) && i !== 'categorias'} />{t}{h === 'jaba' && n > 0 && <b key={n}>{n}</b>}</a></li>)}</ul></nav>
    <Aviso /><Ajustes />
  </>;
}

vestir();
const raiz = document.getElementById('app');
cargar().then(() => { raiz.textContent = ''; render(<App />, raiz); if (!document.getElementById('datos') && 'serviceWorker' in navigator && import.meta.env.PROD) navigator.serviceWorker.register('sw.js').catch(() => {}) })
  .catch(e => { console.error(e); raiz.innerHTML = '<div class="vacio"><h1>No pudimos cargar los precios</h1><p>Revisa la conexión y recarga la página.</p></div>' });
