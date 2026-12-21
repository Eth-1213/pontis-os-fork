function fit(){
 let z=Math.min(innerWidth/1440,innerHeight/900)
 $.style.transform='scale('+z+')'
 $.style.marginLeft=(innerWidth-1440*z)/2+'px'
 $.style.marginTop=(innerHeight-900*z)/2+'px'
}
let color='#b4c6ff',playing=false,category='Toutes'
const q=s=>$.querySelector(s),all=s=>[...$.querySelectorAll(s)]
const apps=[['Firefox','Debian','flame'],['Spotify','Flatpak','music'],['VLC','Debian','cone'],['Krita','AppImage','palette'],['Signal','Android','message-circle'],['Notes','Windows','notebook-pen']]
function clock(){
 let t=new Date(),time=t.toLocaleTimeString('fr',{hour:'2-digit',minute:'2-digit'})
 q('h1').textContent=time
 q('article small').textContent=t.toLocaleDateString('fr',{weekday:'long',day:'numeric',month:'long'}).toUpperCase()
 q('header time').textContent=time+'　·　Aperçu Pulsar'
}
function updateResults(s=''){
 let hits=apps.filter(([name,src])=>((v===2||category==='Toutes')||src===category)&&name.toLowerCase().includes(s.toLowerCase()))
 active().querySelector('.results').innerHTML=hits.map(([name,src,k])=>`<button class="line" onclick="show(${5+apps.findIndex(a=>a[0]===name)},this.firstElementChild)">${ic(k,26)}${name}<i></i><small>${src}</small></button>`).join('')||'<p>Aucune application trouvée</p>'
}
let timer
function notice(s){
 clearTimeout(timer);q('output').textContent=s;timer=setTimeout(()=>q('output').textContent='',2600)
}
const running=new Set()
const dockItems=[3,2,1,5,6,7,8,9,10,4,0]
const glyphs=['panels-top-left','blocks','grid-2x2','folder','settings',...apps.map(a=>a[2])]
const labels=[...views,...apps.map(a=>a[0])]
const colors=['485585','614acb','178881','237edc','68718d','ef5027','128750','eb7813','9a48d4','396adf','bd4c85']
let flight
const active=()=>q('section:last-of-type')
function focusWindow(win){
 if(active()!==win) $.append(win)
 v=+win.dataset.page
 syncDock()
}
function desktop(){
 flight?.finish()
 all('section').forEach(el=>el.remove())
 v=0
 syncDock()
}
function show(page,source){
 const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches
 const closing=!page
 if(closing && flight?.opening && !reduced){
  flight.opening=false
  flight.win.inert=true
  flight.animations.forEach(a=>a.reverse())
  return
 }
 flight?.finish()
 const id=page||v
 if(!id)return
 const pin=q('.pin[aria-label="'+labels[id]+'"] span')
 const origin=(source||pin).getBoundingClientRect()
 let win=q('section[data-page="'+id+'"]')
 if(!closing){
  if(win){
   focusWindow(win)
   return
  }
  drawPage(page)
  win=active()
 }else{
  win.inert=true
 }
 function settle(){
  if(!closing && !win.inert)return
  win.remove()
  if(active())focusWindow(active())
  else{v=0;syncDock()}
 }
 if(reduced){settle();return}
 const box=win.getBoundingClientRect(),z=$.getBoundingClientRect().width/1440
 const dx=(origin.x+origin.width/2-box.x-box.width/2)/z
 const dy=(origin.y+origin.height/2-box.y-box.height/2)/z
 const w=box.width/z,h=box.height/z,start=origin.height/box.height
 // Carry the original dock tile inside the expanding window.
 // The temporary tile holds its slot and resolves from blur once clear.
 const slot=source?null:pin.cloneNode(true)
 const badge=source?pin.cloneNode(true):pin
 if(slot){
  slot.setAttribute('aria-hidden','true')
  pin.replaceWith(slot)
 }
 badge.className='badge'
 badge.style.setProperty('--size',h*34/60+'px')
 win.append(badge)
 win.style.zIndex=6
 const frames=[],icons=[],returns=[]
 const response=x=>1-(1+x)*Math.exp(-x)
 function smooth(u){
  u=Math.max(0,Math.min(1,u))
  return u*u*(3-2*u)
 }
 // The real tile leads the last part of the descent, independently of the sheet.
 if(closing){
  badge.className='landing'
  badge.style.left=win.offsetLeft+w/2-30+'px'
  badge.style.top=win.offsetTop+h/2-30+'px'
  $.append(badge)
 }
 // The tile briefly undershoots its resting size before expanding in place.
 // Time in ms, width and height relative to the dock tile.
 const sizes=[[0,4,4],[100,2.5,2.65],[135,1.55,1.86],[165,1.15,1.4],
  [200,.86,1.01],[235,.71,.78],[260,.70,.73],[290,.74,.76],
  [340,.84,.85],[400,.94,.94],[470,.99,.99],[560,1,1]]
 const duration=closing?560:500
 function returnFrame(progress){
  const ms=progress*duration
  const t=Math.min(1,ms/360)
  const shrink=response(10*t)/response(10)
  const travel=response(5.75*progress*560/360)/response(5.75*560/360)
  const bend=4*travel*(1-travel)
  const tile=smooth((t-.25)/.112)
  const s=1-(1-start)*shrink
  const inset=(w-h)/2*smooth((t-.19)/.31)
  const radius=36*(1-shrink)+origin.height/z*.30*shrink+12*bend
  const x=dx*travel
  const y=dy*travel-52*bend
  frames.push({
   transform:`translate3d(${x}px,${y}px,0) scale(${s}) perspective(1280px) skewX(${-dx*.012*bend}deg) rotateX(${17*bend}deg)`,
   clipPath:`inset(0px ${inset}px round ${radius/s}px)`,
   opacity:1-smooth((t-.30)/.075)
  })
  const index=sizes.findIndex(row=>row[0]>=ms)
  const a=sizes[Math.max(0,index-1)],b=sizes[index]
  const mix=(ms-a[0])/(b[0]-a[0]||1)
  const scale=k=>(a[k]+(b[k]-a[k])*mix)*origin.height/(60*z)
  icons.push({
   opacity:tile,
   transform:`translate3d(${x}px,${y}px,0) skewX(${-dx*.009*bend}deg) scale(${scale(1)},${scale(2)})`
  })
  returns.push({opacity:1-smooth(t/.12)})
 }
 for(let i=0;i<=60;i++){
  const t=i/60
  if(closing){returnFrame(t);continue}
  // Lift the square first, then let its top edge lead the expansion.
  const travel=response(7.7*t)/response(7.7)
  const growth=response(9*Math.max(0,t-.115))/response(9*.885)
  const p=.14*travel+.86*growth
  const bend=4*p*(1-p)
  const s=start+(1-start)*p
  const inset=(w-h)/2*(1-growth)**5
  const radius=origin.height/z*.30*(1-p)+36*p+13*bend
  const x=dx*(1-travel),y=dy*(1-travel)*(1-.28*travel)
  const tilt=Math.min(1,Math.max(0,dy/320))*bend
  frames.push({
   transform:`translate3d(${x}px,${y}px,0) scale(${s}) perspective(1280px) skewX(${dx*.012*bend}deg) rotateX(${-18*tilt}deg)`,
   clipPath:`inset(0px ${inset}px round ${radius/s}px)`
  })
  const reveal=smooth((t-.135)/.145)
  icons.push({opacity:1-reveal,transform:`scale(${(start+.42*p)/s})`})
  const restore=smooth((t-.26)/.49)
  returns.push({opacity:restore,filter:`blur(${(1-restore)*10}px)`})
 }
 const timing={duration,fill:'both'}
 const animations=[win.animate(frames,timing)]
 if(closing)animations.push(badge.animate(icons,timing))
 else animations.push(badge.animate(icons.map(({opacity})=>({opacity})),timing),
  badge.firstElementChild.animate(icons,timing))
 if(slot)animations.push(slot.animate(returns,timing))
 const state={win,animations,opening:!closing,finish(){
  if(flight!==state)return
  flight=null
  animations.forEach(a=>a.cancel())
  badge.style.removeProperty('left')
  badge.style.removeProperty('top')
  badge.remove()
  if(slot){
   badge.className=''
   badge.style.removeProperty('--size')
   slot.replaceWith(badge)
  }
  win.style.zIndex=''
  settle()
 }}
 flight=state
 animations[0].onfinish=state.finish
}
function syncDock(){
 all('.pin').forEach((el,i)=>{
  el.classList.toggle('running',running.has(dockItems[i]))
  el.setAttribute('aria-pressed',v===dockItems[i])
 })
}
function drawPage(page){

 if(page)running.add(page)
 if(!q('output')){
 v=0;n=3;render()
 }
 v=page;document.title='Pontis OS · Pulsar'
 $.style.setProperty('--a',color)
 q('header').innerHTML=ic('waypoints',24)+'<button onclick="show(2)">Pontis OS</button><i></i><time></time><i></i>'+ic('wifi')+ic('volume-2')+ic('battery-full')
 clock()
 q('aside').innerHTML='<div class="row">'+ic('music',30)+'<b>Horizon<br><small>Solstice</small></b><i></i><button class="play" onclick="playing=!playing;this.textContent=playing?&quot;Ⅱ&quot;:&quot;▶&quot;">'+(playing?'Ⅱ':'▶')+'</button></div><progress value="42" max="100"></progress>'
 if(!q('output')){
 q('nav').innerHTML=dockItems.map(j=>`<button class="pin ${running.has(j)?'running':''}" aria-label="${labels[j]}" aria-pressed="${v===j}" onclick="${j?'show(v==='+j+'?0:'+j+')':'desktop()'}"><span style="--shade:#${colors[j]}">${ic(glyphs[j],34)}</span><small>${labels[j]}</small></button>`).join('')
 $.insertAdjacentHTML('beforeend','<output></output>')
 q('#wall').onclick=desktop
 }
 syncDock()
 if(!v)return
 $.insertAdjacentHTML('beforeend','<section></section>')
 const bar='<div class="title">'+ic(glyphs[v])+' '+labels[v]+'<i></i>'+['Réduire','Agrandir','Fermer'].map((s,i)=>`<button title="${s}" onclick="${i===1?'toggleZoom()':i===2?'running.delete(v);show(0)':'show(0)'}">${ic(['minus','square','x'][i])}</button>`).join('')+'</div>'
 let content=''
 if(v>=5){
 content=`<div style="text-align:center;padding:105px 0">${ic(glyphs[v],85)}<h2>${labels[v]}</h2><p>${apps[v-5][1]} · Lancement simulé</p><button class="on" style="padding:14px 24px" onclick="show(1)">Voir les applications</button></div>`
 }else if(v===1||v===2){
 if(v===1)category='Toutes'
 content='<input class="query" placeholder="Rechercher une application" oninput="updateResults(this.value)">'+(v===1?'<div class="chips">'+['Toutes','Windows','Android','Debian','Flatpak','AppImage'].map(s=>`<button onclick="filterApps(this)" class="${s==='Toutes'?'on':''}">${s}</button>`).join('')+'</div>':'')+'<div class="results"></div>'
 }else if(v===3){
 content='<h2>Dossier personnel</h2><div class="dirs">'+['Documents','Images','Musique','Vidéos','Partage','Bureau'].map(s=>`<button class="tile" onclick="notice('${s} · dossier de démonstration')">${ic('folder',38)}${s}</button>`).join('')+'</div>'
 }else{
 content='<h2>Apparence</h2><p>Couleur d’accent</p><div class="row">'+['#b4c6ff','#a5f3ff','#ffc1da','#e6ff77','#ffb88f'].map(c=>`<button class="swatch" style="background:${c}" onclick="setAccent(this,'${c}')">${c===color?'✓':''}</button>`).join('')+'</div><p>Intensité du fond</p><input type="range" min="20" max="100" value="'+brightness+'" oninput="brightness=this.value;paint()">'
 }
 const win=active()
 win.dataset.page=v
 win.addEventListener('pointerdown',()=>{
  if(active()!==win){flight?.finish();focusWindow(win)}
 })
 win.addEventListener('focusin',()=>{if(active()!==win){flight?.finish();focusWindow(win)}})
 const positions=[[185,105],[480,126],[86,85],[342,95]]
 const [x,y]=positions[(v-1)%positions.length]
 win.style.setProperty('--x',x+'px')
 win.style.setProperty('--y',y+'px')
 win.innerHTML=bar+'<div class="inner">'+content+'</div>'
 if(v<3){updateResults();if(v===2)active().querySelector('input').focus()}
}
function toggleZoom(){active().classList.toggle('big')}
function setAccent(button,c){
 color=c
 $.style.setProperty('--a',c)
 all('.swatch').forEach(b=>b.textContent=b===button?'✓':'')
}
function filterApps(el){category=el.textContent;all('.chips button').forEach(b=>b.classList.toggle('on',b===el));updateResults(active().querySelector('input').value)}
let brightness=100
function paint(){document.body.style.setProperty('--bright',brightness+'%')}
onresize=fit;onkeydown=e=>{if(e.key==='Escape')show(0);if(e.ctrlKey&&e.key==='k'){e.preventDefault();show(2)}}
setInterval(clock,30000)
drawPage(0)
</script>
<style>
body{background:#101335}footer{display:none}#wall{filter:brightness(var(--bright,100%))}
button,input{font:inherit;color:inherit;background:transparent;border:0;cursor:pointer}button:hover{background:var(--soft);transform:scale(1.04)}button{transition:.18s;border-radius:30px}
.dock{width:102px;display:grid;justify-items:center;gap:5px;padding:12px 0}.dock small{opacity:1}
.on,.play{background:var(--a)!important;color:#141b36!important}
.play,.swatch{width:52px;height:52px;color:#121632}
progress{width:100%;accent-color:var(--a)}
main.v3>section{top:126px;left:200px;height:630px;width:850px;animation:none}
main.v3>section.big{top:96px;left:175px;width:1210px;height:745px}
.inner{padding:10px 32px}.title button{display:grid;place-items:center;width:38px;height:38px}
.query{width:100%;background:var(--soft);padding:17px 24px;border-radius:40px;cursor:text}
input::placeholder{color:#ced7fc}.chips{display:flex;gap:5px;margin:18px 0}.chips button{padding:10px 16px;background:var(--soft)}
.results{margin-top:15px;border-radius:26px;overflow:hidden}.line{width:100%;height:58px;margin:0 0 4px;padding:8px 24px}.line:hover{transform:none;background:#424e7d}
.dirs{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:30px}.dirs button{background:var(--soft)}
output:not(:empty){position:absolute;bottom:45px;left:50%;transform:translateX(-50%);padding:16px 30px;border-radius:40px}
@keyframes enter{from{opacity:.5;transform:translateY(10px)}}
</style>

<style>
main.v3>nav{left:50%;bottom:18px;transform:translateX(-50%);flex-direction:row;gap:4px;padding:11px 14px 16px;border-radius:31px;background:#454e7f99;border:1px solid #ffffff4a;box-shadow:0 12px 28px #07081e66,inset 0 1px #fff3;backdrop-filter:blur(27px) saturate(155%);z-index:5}
.pin{position:relative;padding:0 5px;height:60px;display:grid;place-items:center;transition:padding .16s}
.pin span{display:grid;place-items:center;background:linear-gradient(155deg,#ffffff45,transparent 73%),var(--shade);width:60px;height:60px;border-radius:18px;color:white;box-shadow:inset 0 1px 2px #fff7,0 3px 7px #10132c66;transition:transform .18s;transform-origin:bottom}
.pin:hover,.pin:focus-visible{padding:0 20px;transform:none;background:none}
.pin:is(:hover,:focus-visible) span{transform:scale(1.46)}
.pin:hover+.pin span,.pin:has(+.pin:hover) span{transform:scale(1.14)}
.pin small{position:absolute;bottom:99px;background:#1b2143;color:white;padding:8px 14px;border-radius:15px;opacity:0;pointer-events:none;white-space:nowrap}
.pin:is(:hover,:focus-visible) small{opacity:1}
.pin.running:after{content:'';position:absolute;bottom:-11px;width:6px;height:6px;background:white;border-radius:6px}
.pin.running[aria-pressed=true]:after{width:17px;background:var(--pop)}
.pin:last-child{margin-left:15px}
.pin:last-child:before{content:'';position:absolute;left:-10px;width:1px;height:49px;background:#fff6}
main.v3>section{top:var(--y);left:var(--x);background:color-mix(in srgb,var(--p2) 97%,transparent);backdrop-filter:none}
main.v3>section:not(:last-of-type){filter:brightness(.84)}
main.v3>section:last-of-type{box-shadow:0 18px 48px #07082055!important}
main>output{z-index:7;pointer-events:none}
main.v3>section.big{top:83px;left:38px;width:1364px;height:676px}
main>output:not(:empty){bottom:152px}
@media(prefers-reduced-motion:reduce){.pin,.pin span{transition:none}}
</style>

<style>
.pin span,.badge{background:linear-gradient(155deg,#ffffff45,transparent 73%),var(--shade)}
.pin:has([aria-hidden=true]) small{display:none}
.landing{position:absolute;z-index:7;pointer-events:none;width:60px;height:60px;border-radius:18px;color:white;display:grid;place-items:center;background:linear-gradient(155deg,#ffffff45,transparent 73%),var(--shade);box-shadow:inset 0 1px 2px #fff7,0 3px 7px #10132c66}
.badge{position:absolute;inset:0;display:grid;place-items:center;color:white;pointer-events:none}
.badge svg{width:var(--size);height:var(--size);max-width:none}
.pin:hover,.pin:focus-visible{padding:0 5px}
.pin:is(:hover,:focus-visible) span{transform:scale(1.27);z-index:2}
.pin:hover+.pin span,.pin:has(+.pin:hover) span{transform:scale(1.04)}
.pin small{bottom:85px}
nav:has(.pin:active) small{opacity:0}
@media(prefers-reduced-motion:reduce){main *{transition:none!important}}
</style>
