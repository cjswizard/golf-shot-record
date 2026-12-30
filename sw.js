/* 홈 화면 앱 설치용. 항상 인터넷의 최신 파일을 먼저 쓰고, 연결이 안 될 때만 저장해 둔 것을 씀 */
const C='golf-shot-map-v1'; /* v2: 최신 확인 */
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=='GET'||u.origin!==location.origin)return;
  /* 브라우저 임시 저장(최대 10분)도 거치지 않고 서버에 바뀌었는지 꼭 물어봄 → 고친 내용이 바로 보이게 */
  const nav=e.request.mode==='navigate'||/\.(html|json|js)$/.test(u.pathname)||u.pathname.endsWith('/');
  e.respondWith(fetch(nav?e.request.url:e.request,nav?{cache:'no-cache',credentials:'same-origin'}:undefined).then(r=>{if(r.ok){const cp=r.clone();caches.open(C).then(c=>c.put(e.request,cp))}return r})
    .catch(()=>caches.match(e.request,{ignoreSearch:true})));
});
