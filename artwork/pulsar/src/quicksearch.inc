<style>
.qs-trigger{display:flex;align-items:center;gap:7px;padding:8px 14px;background:#ffffff15;min-height:40px}
#qs{--accent:#a5f3ff;--muted:#bbc4df;--line:#dae5ff20;font:500 16px Flex,system-ui;color:#f7f8ff;background:linear-gradient(120deg,#242b49f7,#141932f7);border:1px solid #dbeaff44;border-radius:28px;box-shadow:0 30px 100px #03061cb3,inset 0 1px #fff1;backdrop-filter:blur(36px);padding:0;width:min(660px,95vw);margin:clamp(12px,13dvh,165px) auto auto;max-height:84dvh;overflow:hidden}
#qs[open]{display:flex;flex-direction:column;animation:qs-in .19s ease-out}
#qs::backdrop{background:#05082555}
@keyframes qs-in{from{opacity:0;transform:translateY(-8px) scale(.975)}}
#qs button{color:inherit;transform:none;background:transparent;padding:9px 14px;border-radius:14px;font-size:14px;min-height:40px;white-space:nowrap}
#qs button:hover{background:#fff1}
#qs .qs-field,#qs .qs-foot,#qs [role=option],#qs-filters{display:flex;align-items:center;gap:12px}
.qs-field{padding:16px 21px 10px;color:var(--accent)}
#qs input:not([type=range]){width:0;flex:1;outline:none;color:white;font:480 clamp(18px,3vw,26px) Flex,system-ui;cursor:text;padding:0}
#qs input::placeholder{color:var(--muted)}
#qs #qs-close{color:var(--muted);font-size:18px}
#qs-filters{padding:0 20px 12px;gap:8px;overflow:auto;border-bottom:1px solid var(--line);flex:none;scrollbar-width:none}
#qs-filters button{display:flex;align-items:center;gap:8px;color:var(--muted);border:1px solid var(--line);min-height:44px}
#qs-filters button[aria-pressed=true]{background:#a5f3ff20;color:var(--accent)}
.qs-body{display:flex;flex-direction:column;min-height:0;max-height:394px}
.qs-left{display:flex;flex-direction:column;min-height:0}
#qs-list{padding:0 10px 10px;overflow:auto;overscroll-behavior:contain;scrollbar-width:thin}
#qs [role=option]{border-radius:14px;padding:10px 13px;cursor:pointer;min-height:62px}
#qs [role=option]:hover{background:#ffffff0d}
#qs [aria-selected=true],#qs [aria-selected=true]:hover{background:#627fc754;box-shadow:inset 0 0 0 1px #aacbff48}
#qs [aria-selected=true]::after{content:'↵';color:var(--accent);font-size:20px}
.qs-icon{width:40px;height:40px;border-radius:13px;color:white;display:grid;place-items:center;flex:none;background:linear-gradient(155deg,#ffffff40,transparent 70%),var(--shade);box-shadow:inset 0 1px 2px #fff5,0 3px 8px #06091a30}
#qs small{font:480 13px Flex,system-ui;letter-spacing:0;color:var(--muted);margin-left:auto;text-align:right}
#qs-status{padding:16px 23px 9px;font-size:13px;color:var(--muted)}
.qs-foot{padding:10px 22px;border-top:1px solid var(--line);color:var(--muted);font-size:13px;justify-content:space-between;flex:none}
.qs-foot kbd{font:inherit;display:inline-block;padding:3px 6px;background:#fff1;border:1px solid #ffffff12;border-radius:6px;margin-right:5px}
#qs .qs-empty{padding:20px;line-height:1.6;color:var(--muted)}
#qs .qs-row{position:relative}
#qs .qs-row [role=option]{padding-right:56px}
#qs .qs-row .star{position:absolute;right:5px;top:50%;transform:translateY(-50%);border:none;color:var(--muted)}
#qs .qs-row .star[aria-pressed=true]{color:#ffdc83}
#qs .qs-controls{display:flex;align-items:center;justify-content:center;gap:14px;padding:6px 0 12px}
#qs .qs-controls input{width:65%;accent-color:var(--accent)}
#qs .star{font-size:23px;line-height:23px;border:1px solid #ffffff32}
#qs .palette button{min-width:38px;border:4px solid #1b2138;border-radius:100%}
#qs .palette button[aria-pressed=true]{outline:2px solid white}
#qs .qs-name{min-width:0;overflow-wrap:anywhere}
#qs [role=option] .qs-name{max-width:60%}
@media(max-height:680px){#qs{margin-top:3dvh;max-height:94dvh}}
@media(max-width:700px),(max-height:470px){
 .qs-body{display:flex;flex-direction:column;height:auto;overflow:auto}
 .qs-left{min-height:0;flex:auto}
 #qs-list{max-height:42dvh}
 #qs .qs-field{padding:12px;gap:6px}
 #qs-filters{padding:0 9px 8px}
 #qs [role=option]{gap:9px;padding:7px 10px;min-height:54px}
 #qs small{max-width:32%}
 #qs .qs-foot{display:none}
}
@media(prefers-reduced-motion:reduce){#qs[open]{animation:none}}
#qs #qs-apps{display:flex;align-items:center;gap:7px;min-height:44px}
#qs #qs-back{color:var(--accent);padding:8px;min-height:44px}
#qs.gallery #qs-filters,#qs.gallery #qs-apps{display:none}
#qs.gallery #qs-list{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;padding:4px 16px 18px}
#qs.gallery #qs-status{font-weight:700;color:white;font-size:21px;padding:8px 24px 16px}
#qs.gallery [role=option]{flex-direction:column;padding:16px 4px;gap:10px;font-size:15px}
#qs.gallery [role=option]::after{display:none}
#qs.gallery .qs-name{max-width:100%}
#qs.gallery .qs-icon{width:64px;height:64px;border-radius:19px}
#qs.gallery .qs-empty{grid-column:1/-1}
#qs.gallery .qs-body{max-height:470px}
#qs.gallery .qs-row{display:grid}
#qs.gallery [aria-selected=true]::after{display:none}
@media(max-width:520px){
 #qs.gallery #qs-list{grid-template-columns:repeat(3,minmax(0,1fr));gap:4px;padding:4px 8px 12px}
 #qs.gallery .qs-icon{width:52px;height:52px;border-radius:16px}
 #qs.gallery [role=option]{font-size:13px}
 #qs #qs-apps,#qs-filters button{padding:8px;font-size:13px}
 #qs-filters{gap:4px}
 #qs #qs-apps svg{display:none}
 #qs.gallery .qs-field>svg{display:none}
}
</style>
<dialog id="qs" aria-label="QuickSearch">
 <div class="qs-field">
  <input id="qs-input" role="combobox" aria-label="Rechercher dans Pontis OS" aria-controls="qs-list" aria-autocomplete="list" aria-expanded="true" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="go" placeholder="QuickSearch" maxlength="120">
  <button id="qs-clear" hidden>Effacer</button>
  <button id="qs-close" aria-label="Fermer QuickSearch">✕</button>
 </div>
 <div id="qs-filters" role="group" aria-label="Galeries"><button id="qs-apps">Applications</button><button id="qs-files">Fichiers</button></div>
 <div class="qs-body">
  <div class="qs-left"><div role="status" id="qs-status"></div><div role="listbox" aria-label="Résultats" id="qs-list"></div></div>
 </div>
 <div class="qs-foot"><span><kbd>↑ ↓</kbd>Parcourir　　 <kbd>↵</kbd>Choisir</span><span><kbd>Échap</kbd>Fermer</span></div>
</dialog>
<script>
function openApps(){quickSearch.open('Apps')}
function openSearch(){quickSearch.open()}
const quickSearch=(()=>{
 const panel=document.getElementById('qs')
 const field=panel.querySelector('input'),list=panel.querySelector('#qs-list')
 const clear=panel.querySelector('#qs-clear'),status=panel.querySelector('#qs-status')
 field.insertAdjacentHTML('beforebegin',ic('search',27))
 const normalize=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')
 const entries=[]
 function add(name,type,id,keywords,run,icon=glyphs[id]){
  entries.push({name,type,id,icon,run,terms:normalize([name,type,keywords].join(' '))})
 }
 const hints=['','boutique logiciels','menu','explorateur','preferences systeme','internet navigateur web','musique audio','video lecteur','dessin peinture','messages','texte']
 for(let id=3;id<labels.length;id++){
  add(labels[id],id>=5?'Application · '+apps[id-5][1]:'Système',id,hints[id],()=>show(id))
 }
 for(const name of ['Documents','Images','Musique','Vidéos','Partage','Bureau']){
  add(name,'Dossier',3,'fichiers',()=>{
   show(3)
   active().querySelector('.qs-back')?.click()
   const folder=all('section[data-page="3"] .tile').find(b=>b.textContent.trim()===name)
   folder?.focus({preventScroll:true})
   notice(name+' · dossier de démonstration')
  })
 }
 // Local sample documents for the prototype.
 const documents=[
  ['Bienvenue.txt','Bienvenue sur Pontis OS. Utilise Alt + Espace pour ouvrir QuickSearch.'],
  ['Notes de projet.md','Pontis OS · Pulsar\n\nBureau, dock et animations V7.\nLogo retenu — P1 Retour.'],
  ['Raccourcis.txt','Alt + Espace — QuickSearch\n↑ ↓ — Parcourir les résultats\nEntrée — Ouvrir\nÉchap — Fermer']
 ]
 for(const [name,contents] of documents){
  add(name,'Document',3,'fichiers documents '+contents,()=>{
   show(3)
   const inner=active().querySelector('.inner')
   inner.querySelector('.qs-back')?.click()
   const original=Array.from(inner.childNodes)
   const back=document.createElement('button')
   back.className='tile qs-back'
   back.textContent='← Dossier personnel'
   back.onclick=()=>inner.replaceChildren(...original)
   const title=document.createElement('h2'),text=document.createElement('p')
   title.textContent=name
   text.style.whiteSpace='pre-line'
   text.textContent=contents
   inner.replaceChildren(back,title,text)
  },'file')
 }
 function setting(selector){
  show(4)
  active().querySelector(selector).focus({preventScroll:true})
 }
 add('Couleur d’accent','Réglage',4,'theme apparence couleur',()=>setting('.swatch'))
 add('Intensité du fond','Réglage',4,'luminosite fond ecran',()=>setting('input'))
 add('Afficher le bureau','Action',0,'masquer fenetres',desktop)
 add('Lecture ou pause','Action',6,'musique media',()=>q('.play').click())
 // Parse arithmetic without executing input as JavaScript.
 function calculate(raw){
  const text=raw.replace(/^=/,'').replace(/,/g,'.').replace(/[×x]/g,'*').replace(/÷/g,'/')
  if(text.length>120||!/[+*/()-]/.test(text))return
  const tokens=text.match(/\d+\.?\d*|\.\d+|\S/g)||[]
  let pos=0
  function atom(){
   const token=tokens[pos++]
   if(token==='-')return -atom()
   if(token==='('){
    const n=sum()
    return tokens[pos++]===')'?n:NaN
   }
   return Number(token)
  }
  function product(){
   let n=atom()
   while(['*','/'].includes(tokens[pos]))n=tokens[pos++]==='*'?n*atom():n/atom()
   return n
  }
  function sum(){
   let n=product()
   while(['+','-'].includes(tokens[pos]))n=tokens[pos++]==='+'?n+product():n-product()
   return n
  }
  const result=sum()
  if(pos===tokens.length&&Number.isFinite(result))return result.toLocaleString('fr',{maximumSignificantDigits:13,useGrouping:false})
 }
 const files=panel.querySelector('#qs-files')
 const library=panel.querySelector('#qs-apps')
 const back=document.createElement('button')
 back.id='qs-back'
 back.setAttribute('aria-label','Retour à QuickSearch')
 back.textContent='←'
 back.hidden=true
 field.parentElement.prepend(back)
 library.insertAdjacentHTML('afterbegin',ic('grid-2x2',18))
 files.insertAdjacentHTML('afterbegin',ic('folder',18))
 let results=[],selected=0,tab=null,previousQuery=''
 function switchView(view){
  tab=view
  field.value=previousQuery
  panel.classList.toggle('gallery',!!tab)
  panel.setAttribute('aria-label',tab||'QuickSearch')
  field.placeholder=tab==='Apps'?'Rechercher une app':tab?'Rechercher un fichier':'QuickSearch'
  field.setAttribute('aria-label',field.placeholder)
  back.hidden=!tab
  renderResults()
  field.focus()
 }
 function browse(view){
  previousQuery=field.value
  switchView(view)
 }
 library.onclick=()=>browse('Apps')
 files.onclick=()=>browse('Fichiers')
 back.onclick=()=>switchView(null)
 const recent=[]
 const favourites=new Set()
 try{
  const saved=JSON.parse(localStorage.getItem('pontis.quick.favorites')||'[]')
  for(const entry of entries)if(saved.includes(entry.name))favourites.add(entry)
 }catch{}
 for(const e of entries){
  e.group=e.type==='Dossier'||e.icon==='file'?'Fichiers':e.type==='Action'||e.type==='Réglage'?null:'Apps'
 }
 // Allow one insertion, deletion, substitution or transposition per word.
 function almost(a,b){
  if(a.length<4||Math.abs(a.length-b.length)>1)return false
  if(a.length<b.length)[a,b]=[b,a]
  let i=0
  while(i<b.length&&a[i]===b[i])i++
  if(a.length>b.length)return a.slice(i+1)===b.slice(i)
  return a.slice(i+1)===b.slice(i+1)||
   (a[i]===b[i+1]&&a[i+1]===b[i]&&a.slice(i+2)===b.slice(i+2))
 }
 function score(entry,term){
  const name=normalize(entry.name)
  if(name===term)return 0
  if(name.startsWith(term))return 1
  if(name.includes(term))return 2
  let rank=3
  for(const word of term.split(/\s+/)){
   if(entry.terms.includes(word))continue
   if(!entry.terms.split(/\s+/).some(s=>almost(word,s)))return Infinity
   rank=4
  }
  return rank
 }
 function convert(raw){
  const units=[{mm:.001,cm:.01,m:1,km:1000,mi:1609.344},{mg:.001,g:1,kg:1000,lb:453.59237},{s:1,min:60,h:3600,j:86400},{ml:.001,cl:.01,l:1}]
  const match=normalize(raw).match(/^([+-]?\d+(?:[.,]\d+)?)\s*([a-z°]+)\s*(?:en|vers|to|→)\s*([a-z°]+)$/)
  if(!match)return
  const [,value,from,to]=match,n=Number(value.replace(',','.'))
  const group=units.find(g=>Object.hasOwn(g,from)&&Object.hasOwn(g,to))
  let out
  if(group)out=n*group[from]/group[to]
  else if(/^°?c$/.test(from)&&/^°?f$/.test(to))out=n*1.8+32
  else if(/^°?f$/.test(from)&&/^°?c$/.test(to))out=(n-32)/1.8
  if(Number.isFinite(out))return out.toLocaleString('fr',{maximumSignificantDigits:10,useGrouping:false})+' '+(to.endsWith('c')||to.endsWith('f')?'°'+to.slice(-1).toUpperCase():to)
 }
 function choose(i){
  const entry=results[i]
  if(!entry)return
  if(entry.calc){
   field.value=entry.name.split(' ')[0]
   field.focus()
   field.select()
   renderResults()
   return
  }
  if(recent.includes(entry))recent.splice(recent.indexOf(entry),1)
  recent.unshift(entry)
  recent.length=Math.min(5,recent.length)
  panel.close()
  entry.run()
 }
 function icon(e,size){
  const span=document.createElement('span')
  span.className='qs-icon'
  span.style.setProperty('--shade','#'+colors[e.id])
  if(e.icon==='file')span.style.setProperty('--shade','#5965b7')
  span.innerHTML=ic(e.icon,size)
  return span
 }
 function addControls(e,container){
  if(e.type!=='Réglage')return
  const controls=document.createElement('div')
  controls.className='qs-controls'
  container.append(controls)
  if(e.name==='Intensité du fond'){
   const desc=document.createElement('span')
   const range=document.createElement('input')
   range.type='range';range.min=20;range.max=100;range.value=brightness
   range.setAttribute('aria-label',e.name)
   range.oninput=()=>{
    brightness=range.value
    paint()
    desc.textContent=brightness+' %'
    const other=q('section[data-page="4"] input')
    if(other)other.value=brightness
   }
   desc.textContent=brightness+' %'
   controls.append(range,desc)
  }
  if(e.name==='Couleur d’accent'){
   const row=document.createElement('div')
   row.className='palette'
   for(const c of ['#b4c6ff','#a5f3ff','#ffc1da','#e6ff77','#ffb88f']){
    const btn=document.createElement('button')
    btn.style.background=c
    btn.setAttribute('aria-label','Couleur '+c)
    btn.setAttribute('aria-pressed',color===c)
    btn.onclick=()=>{
     setAccent(all('.swatch')[Array.from(row.children).indexOf(btn)],c)
     panel.style.setProperty('--accent',c)
     for(const child of row.children)child.setAttribute('aria-pressed',child===btn)
    }
    row.append(btn)
   }
   controls.append(row)
  }
 }
 function addStar(e,row){
   if(e.calc)return
   const star=document.createElement('button')
   star.className='star'
   function mark(){
    const saved=favourites.has(e)
    star.textContent=saved?'★':'☆'
    star.setAttribute('aria-pressed',saved)
    star.setAttribute('aria-label',(saved?'Retirer des favoris · ':'Ajouter aux favoris · ')+e.name)
   }
   mark()
   star.onclick=()=>{
    if(favourites.has(e))favourites.delete(e)
    else favourites.add(e)
    try{localStorage.setItem('pontis.quick.favorites',JSON.stringify([...favourites].map(item=>item.name)))}catch{}
    mark()
   }
   row.append(star)
 }
 function highlight(i){
  if(!results.length)return
  selected=(i+results.length)%results.length
  Array.from(list.querySelectorAll("[role=option]")).forEach((el,j)=>el.setAttribute('aria-selected',j===selected))
  const el=list.querySelectorAll('[role=option]')[selected]
  field.setAttribute('aria-activedescendant',el.id)
  el.scrollIntoView({block:'nearest'})
 }
 function renderResults(){
  const raw=field.value.trim(),term=normalize(raw)
  clear.hidden=!field.value
  const value=convert(raw),calc=value??calculate(raw)
  const pool=entries.filter(e=>!tab||e.group===tab)
  if(tab)pool.sort((a,b)=>Number(b.type==='Dossier')-Number(a.type==='Dossier')||a.name.localeCompare(b.name,'fr'))
  if(calc!==undefined&&!tab)results=[{calc:true,name:calc,id:2,icon:'grid-2x2',type:value?'Conversion':'Calcul'}]
  else if(term)results=pool.map(e=>[e,score(e,term)]).filter(pair=>Number.isFinite(pair[1])).sort((a,b)=>a[1]-b[1]).map(pair=>pair[0])
  else if(tab)results=pool
  else results=[...new Set([...recent,...favourites,...[5,3,6,4,7].map(id=>entries.find(e=>e.id===id))])].slice(0,5)
  status.textContent=term||tab?results.length+' résultat'+(results.length>1?'s':''):recent.length?'Récents et suggestions':'Suggestions'
  if(tab)status.textContent=term?tab+' · '+results.length:tab
  list.replaceChildren()
  field.removeAttribute('aria-activedescendant')
  if(!results.length){
   list.innerHTML='<div class="qs-empty">'+(tab?'Aucun résultat dans « '+tab+' ». Efface la recherche pour tout afficher.':'Aucun résultat. Essaie « Firefox », « Documents » ou « 24 × 7 ».')+'</div>'
  }
  results.forEach((entry,i)=>{
   const el=document.createElement('div')
   el.id='qs-option-'+i
   el.setAttribute('role','option')
   const name=document.createElement('span'),type=document.createElement('small')
   name.className='qs-name'
   name.textContent=entry.name
   type.textContent=entry.type.replace('Application · ','')
   el.append(icon(entry,tab?34:22),name)
   if(!tab)el.append(type)

   el.onclick=()=>choose(i)
   const row=document.createElement('div')
   row.className='qs-row'
   row.append(el)
   if(!tab)addStar(entry,row)
   list.append(row)
   addControls(entry,list)
  })
  list.scrollTop=0
  highlight(0)
 }
 function resizePanel(){
  const viewport=window.visualViewport
  if(!viewport||!panel.open)return
  const reduced=viewport.height<innerHeight-90
  panel.style.marginTop=reduced?(viewport.offsetTop+8)+'px':''
  panel.style.maxHeight=reduced?(viewport.height-16)+'px':''
 }
 window.visualViewport?.addEventListener('resize',resizePanel)
 window.visualViewport?.addEventListener('scroll',resizePanel)
 function open(view=null){
  if(panel.open)return
  previousQuery=''
  panel.showModal()
  resizePanel()
  switchView(view)
 }
 field.oninput=renderResults
 clear.onclick=()=>{field.value='';field.focus();renderResults()}
 panel.querySelector('#qs-close').onclick=()=>panel.close()
 panel.onclick=e=>{
  const b=panel.getBoundingClientRect()
  if(e.target===panel&&(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom))panel.close()
 }
 window.addEventListener('keydown',e=>{
  if(e.isComposing)return
  const toggle=((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k')||(e.altKey&&e.code==='Space')
  if(toggle){
   e.preventDefault();e.stopImmediatePropagation()
   if(!e.repeat)panel.open?panel.close():open()
  }else if(panel.open){
   e.stopImmediatePropagation()
   if(e.key==='Escape'){e.preventDefault();panel.close();return}
   if(e.target!==field)return
   if(tab&&e.key.startsWith('Arrow')&&(!field.value||['ArrowDown','ArrowUp'].includes(e.key))){
    const columns=getComputedStyle(list).gridTemplateColumns.split(' ').length
    e.preventDefault()
    highlight(selected+({ArrowDown:columns,ArrowUp:-columns,ArrowRight:1,ArrowLeft:-1}[e.key]))
    return
   }
   if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();highlight(selected+(e.key==='ArrowDown'?1:-1))}
   if(e.key==='Enter'){e.preventDefault();choose(selected)}
  }
 },true)
 if(location.hash==='#quicksearch')open()
 if(location.hash==='#apps')open('Apps')
 if(location.hash==='#files')open('Fichiers')
 return {open}
})()
</script>
