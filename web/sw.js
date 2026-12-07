// Con conexión: lo más nuevo. Sin conexión, o si tarda más de 6 s: lo último que se vio.
const C = 'cubacomida-v51', BASE = ['./', 'datos.json', 'estilo.css', 'app.js', 'manifest.webmanifest', 'icono.svg'];
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(C).then(c => c.addAll(BASE.map(u => new Request(u, { cache: 'no-cache' }))))) });
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x.startsWith('cubacomida') && x !== C).map(x => caches.delete(x)))).then(() => clients.claim())));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin || e.request.url.includes('/api/')) return;
  const red = fetch(e.request, { cache: 'no-cache' }).then(async r => { if (r.ok) { const copia = r.clone(); caches.open(C).then(c => c.put(e.request, copia)) } return r });
  e.waitUntil(red.catch(() => {}));
  e.respondWith((async () => {
    const guardado = await caches.match(e.request, { ignoreSearch: true });
    if (!guardado) return red;
    return Promise.race([red.catch(() => guardado), new Promise(ok => setTimeout(ok, 6000, guardado))]);
  })());
});
