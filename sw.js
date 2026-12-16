/* Órbita: guarda o jogo e todos os assets no aparelho para funcionar offline */
const V='orbita-v6',CORE=[
  './','index.html','manifest.webmanifest','icon-180.png','icon-192.png','icon-512.png',
  'assets/planets/gas.webp','assets/planets/rocha.webp','assets/planets/oceano.webp','assets/planets/lava.webp',
  'assets/planets/gelo.webp','assets/planets/tempestade.webp','assets/planets/deserto.webp','assets/planets/core.webp',
  'assets/bg/space_1.webp','assets/bg/space_2.webp','assets/bg/space_3.webp',
  'assets/hazards/ast_1.webp','assets/hazards/ast_2.webp','assets/hazards/ast_3.webp','assets/hazards/ast_4.webp','assets/hazards/ast_5.webp',
  'assets/hazards/blackhole.webp','assets/hazards/nebula_zone.webp','assets/hazards/comet.webp',
  'assets/ships/std.webp','assets/ships/delta.webp','assets/ships/agulha.webp','assets/ships/disco.webp','assets/ships/cristal.webp','assets/ships/fenix.webp',
  'assets/ships/red_1.webp','assets/ships/red_2.webp','assets/ships/red_3.webp',
  'assets/ships/violet_1.webp','assets/ships/violet_2.webp','assets/ships/violet_3.webp',
  'assets/ships/green_1.webp','assets/ships/green_2.webp','assets/ships/green_3.webp',
  'assets/ships/pirata_1.webp','assets/ships/pirata_2.webp','assets/ships/neutral.webp',
  'assets/portraits/et_player.webp','assets/portraits/et_red.webp','assets/portraits/et_violet.webp',
  'assets/portraits/et_green.webp','assets/portraits/et_pirate.webp','assets/portraits/et_boss.webp',
  'assets/ui/hero_banner.webp','assets/ui/ic_shield.webp','assets/ui/ic_shock.webp','assets/ui/ic_freeze.webp','assets/ui/ic_coin.webp'
];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>Promise.all(CORE.map(u=>c.add(u).catch(()=>{})))).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;
  const u=new URL(r.url),font=/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname);
  if(u.origin===location.origin&&(r.mode==='navigate'||u.pathname.endsWith('/index.html'))){
    /* página: tenta a versão nova primeiro, cai na guardada se estiver offline */
    e.respondWith(fetch(r).then(res=>{const cp=res.clone();caches.open(V).then(c=>c.put('index.html',cp));return res}).catch(()=>caches.match('index.html')));return}
  if(u.origin===location.origin||font){
    e.respondWith(caches.match(r).then(hit=>hit||fetch(r).then(res=>{if(res.ok){const cp=res.clone();caches.open(V).then(c=>c.put(r,cp))}return res})))}});
