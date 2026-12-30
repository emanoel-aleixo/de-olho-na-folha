const C='folha-73e8c6b282',A=['./','manifest.webmanifest','icone-192.png'];
self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(C).then(c=>c.addAll(A)))});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('folha-')&&x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin||e.request.url.includes('verificado.json'))return;
 const chave=e.request.mode==='navigate'?'./':e.request;
 const rede=fetch(e.request).then(r=>{if(r.ok){const k=r.clone();e.waitUntil(caches.open(C).then(c=>c.put(chave,k)))}return r});
 const guardada=()=>caches.match(chave,{ignoreSearch:true});
 e.respondWith(Promise.race([rede,new Promise(ok=>setTimeout(ok,6000))]).then(async r=>r||await guardada()||rede).catch(async()=>await guardada()||Response.error()))});
