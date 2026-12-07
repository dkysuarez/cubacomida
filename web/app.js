(() => {
  const D = JSON.parse(document.getElementById('datos').textContent);
  const $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  const plano = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  const leer = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d } catch { return d } };
  const guardar = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)) } catch {} };
  const UN = { lb: 'lb', l: 'litro', ud: 'huevo' };
  const PASO = { lb: 1, l: 1, ud: 6 };

  let prov = leer('prov', 2), mon = leer('mon', 'USD'), abierto = null;
  let jaba = leer('jaba', D.muestra ? { arroz: 10, azucar: 4, espagueti: 2, detergente: 2 } : {});
  for (const k in jaba) if (!D.tipos[k]) delete jaba[k];

  const dinero = e => {
    if (mon === 'CUP') return Math.round(e * D.tasas.cup_por_eur).toLocaleString('es') + ' CUP';
    const v = (mon === 'USD' ? e * D.tasas.usd_por_eur : e).toFixed(2);
    return mon === 'USD' ? '$' + v : v + ' €';
  };
  const fecha = f => new Date(f + 'T12:00').toLocaleDateString('es', { day: 'numeric', month: 'short' });
  const url = p => esc(D.tiendas[p.t].b + p.u);
  const llega = p => p.p.includes(prov);
  const opciones = k => D.productos.filter(p => p.k === k && llega(p)).sort((a, b) => a.e / a.c - b.e / b.c);
  const cant = (k, n) => n + ' ' + (D.tipos[k].u === 'ud' ? 'uds' : D.tipos[k].u);
  const cambio = p => {
    if (!p.h) return '';
    const [, antes] = p.h[p.h.length - 2], [f, ahora] = p.h[p.h.length - 1];
    const x = Math.round((ahora / antes - 1) * 100);
    return x ? `, ${x < 0 ? 'bajó' : 'subió'} ${Math.abs(x)}% el ${fecha(f)}` : '';
  };

  function tabla() {
    const ks = Object.keys(D.tipos).filter(k => opciones(k).length);
    $('sub').textContent = ks.length
      ? `En ${D.provincias[prov]}, calculado por libra, litro o huevo. Toca un producto para ver todas las opciones.`
      : `Todavía no hay tiendas con entrega en ${D.provincias[prov]}. Prueba con otra provincia.`;
    $('tabla').innerHTML = ks.map(k => {
      const o = opciones(k), m = o[0], u = UN[D.tipos[k].u], ab = abierto === k;
      return `<li><button class="fila" data-k="${k}" aria-expanded="${ab}"><span>${D.tipos[k].n}<small>${esc(D.tiendas[m.t].n)}</small></span><b>${dinero(m.e / m.c)}</b><i>${u}</i></button>` +
        (ab ? `<div class="ops"><ul>${o.slice(0, 12).map(p => `<li><a href="${url(p)}" target="_blank" rel="noopener">${esc(p.n)}<small>${esc(D.tiendas[p.t].n)}${cambio(p)}</small></a><span class="num">${dinero(p.e)}<small>${dinero(p.e / p.c)} por ${u}</small></span></li>`).join('')}</ul>
        <button class="echar" data-e="${k}">Echar ${cant(k, D.tipos[k].q)} a la jaba</button></div>` : '') + '</li>';
    }).join('');
  }

  // Paquetes enteros: nadie vende 0,3 de un saco.
  const mejor = (k, q, t) => opciones(k).filter(p => !t || p.t === t).map(p => {
    const n = Math.max(1, Math.ceil(q / p.c - 0.03)); // 4 lb y 2 kg cuentan como lo mismo
    return { p, n, e: n * p.e };
  }).sort((a, b) => a.e - b.e)[0];

  function verJaba() {
    const ks = Object.keys(jaba);
    $('items').innerHTML = ks.map(k => `<li><span>${D.tipos[k].n}</span><button data-m="${k}" aria-label="Menos ${D.tipos[k].n}">−</button><output>${cant(k, jaba[k])}</output><button data-s="${k}" aria-label="Más ${D.tipos[k].n}">+</button></li>`).join('');
    if (!ks.length) { $('totales').innerHTML = '<p class="nota">Abre un producto de la tablilla y échalo a la jaba. Aquí verás cuánto cuesta la compra completa en cada tienda.</p>'; return }
    const sumar = t => {
      const r = ks.map(k => [k, mejor(k, jaba[k], t)]);
      return { t, si: r.filter(x => x[1]), no: r.filter(x => !x[1]).map(x => D.tipos[x[0]].n.toLowerCase()), e: r.reduce((s, x) => s + (x[1] ? x[1].e : 0), 0) };
    };
    const porT = Object.keys(D.tiendas).map(sumar).filter(x => x.si.length).sort((a, b) => a.no.length - b.no.length || a.e - b.e);
    const mix = sumar(null);
    const linea = (n, x) => `<div class="tot"><span>${esc(n)}<small>${x.no.length ? 'No tiene ' + x.no.join(', ') : 'Lo tiene todo'}</small></span><b>${dinero(x.e)}</b></div>`;
    const usadas = new Set(mix.si.map(x => x[1].p.t)).size;
    const txt = `Mi compra en CubaComida (${D.provincias[prov]}):\n` + mix.si.map(([, m]) => `${m.n} x ${m.p.n}, ${D.tiendas[m.p.t].n}: ${dinero(m.e)}\n${D.tiendas[m.p.t].b + m.p.u}`).join('\n') + `\nTotal sin envío: ${dinero(mix.e)}`;
    $('totales').innerHTML = porT.map(x => linea('Solo en ' + D.tiendas[x.t].n, x)).join('') +
      (usadas > 1 ? `<div class="tot"><span>Cada cosa donde sale mejor<small>Son ${usadas} pedidos${mix.no.length ? '. Falta ' + mix.no.join(', ') : ''}</small></span><b>${dinero(mix.e)}</b></div>` : '') +
      '<p class="nota">Cuenta paquetes enteros. Confirma el costo de envío en la tienda antes de pagar.</p>' +
      (mix.si.length ? `<a class="wa" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(txt)}">Mandar la lista por WhatsApp</a>` : '');
  }

  let resto = D.resto, espera;
  async function buscar() {
    const q = plano($('q').value.trim());
    if (q.length < 2) { $('res').innerHTML = ''; return }
    if (!resto) {
      $('res').innerHTML = '<li>Cargando el catálogo…</li>';
      try {
        const r = await fetch('catalogo.json');
        if (!r.ok) throw 0;
        resto = await r.json();
      } catch { $('res').innerHTML = '<li>No se pudo cargar el catálogo. Revisa la conexión y vuelve a buscar.</li>'; return }
      return buscar();
    }
    const pal = q.split(/\s+/);
    const r = D.productos.concat(resto).filter(p => llega(p) && pal.every(w => plano(p.n).includes(w))).sort((a, b) => a.e - b.e);
    $('res').innerHTML = r.slice(0, 40).map(p => `<li><a href="${url(p)}" target="_blank" rel="noopener">${esc(p.n)}<small>${esc(D.tiendas[p.t].n)}${cambio(p)}</small></a><span class="num">${dinero(p.e)}</span></li>`).join('') +
      (r.length > 40 ? `<li>Hay ${r.length - 40} más. Escribe otra palabra para afinar.</li>` : '') ||
      '<li>Ninguna tienda lo tiene ahora en esta provincia.</li>';
  }

  function todo() {
    tabla(); verJaba(); buscar();
    $('pie').innerHTML = `<p>${Object.values(D.tiendas).map(t => `Precios de ${esc(t.n)}: ${fecha(t.f)}.`).join(' ')}</p><p>Las tiendas cobran en euros. Los demás precios son una referencia: 1 € = $${D.tasas.usd_por_eur.toFixed(2)} y 1 € = ${D.tasas.cup_por_eur} CUP en el mercado informal (${fecha(D.tasas.fecha_cup)}).</p><p>CubaComida no vende ni cobra. Compras directo en cada tienda.</p>`;
  }

  $('prov').innerHTML = D.provincias.map((p, i) => `<option value="${i}">${p}</option>`).join('');
  $('prov').value = prov; $('mon').value = mon;
  $('prov').onchange = e => { prov = +e.target.value; guardar('prov', prov); todo() };
  $('mon').onchange = e => { mon = e.target.value; guardar('mon', mon); todo() };
  $('q').oninput = () => { clearTimeout(espera); espera = setTimeout(buscar, 200) };
  $('tabla').onclick = e => {
    const f = e.target.closest('[data-k]'), b = e.target.closest('[data-e]');
    if (f) { const k = f.dataset.k; abierto = abierto === k ? null : k; tabla(); $('tabla').querySelector(`[data-k="${k}"]`).focus() }
    if (b) { const k = b.dataset.e; jaba[k] = (jaba[k] || 0) + D.tipos[k].q; guardar('jaba', jaba); verJaba(); b.textContent = `En la jaba: ${cant(k, jaba[k])}` }
  };
  $('items').onclick = e => {
    const b = e.target.closest('button'); if (!b) return;
    const s = b.dataset.s, k = s || b.dataset.m, paso = Math.min(PASO[D.tipos[k].u], D.tipos[k].q);
    jaba[k] += s ? paso : -paso;
    if (jaba[k] <= 0) delete jaba[k];
    guardar('jaba', jaba); verJaba();
    ($('items').querySelector(`[data-${s ? 's' : 'm'}="${k}"]`) || $('q')).focus({ preventScroll: true });
  };

  const viejo = Math.max(...Object.values(D.tiendas).map(t => +new Date(t.f + 'T12:00')));
  const dias = Math.floor((Date.now() - viejo) / 864e5);
  const aviso = D.muestra ? 'Vista previa con una muestra de 32 productos del 7 de diciembre. Faltan casi todos los del catálogo.'
    : dias >= 2 ? `Estos precios son de hace ${dias} días. Conéctate y recarga para ver los de hoy.` : '';
  if (aviso) { $('aviso').textContent = aviso; $('aviso').hidden = false }
  todo();
  if (!D.muestra && 'serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
})();
