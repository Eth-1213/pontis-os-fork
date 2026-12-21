<style>
.qs-trigger{display:flex;align-items:center;gap:7px;padding:8px 14px;background:#ffffff15}
#qs{--accent:#9ceefb;font:500 16px Flex,system-ui;color:#f4f5ff;background:linear-gradient(125deg,#292f50ee,#191d36f7);border:1px solid #fff3;border-radius:26px;box-shadow:0 32px 90px #03061c99,inset 0 1px #fff1;backdrop-filter:blur(36px);padding:0;width:min(664px,94vw);margin:clamp(12px,16dvh,185px) auto auto;max-height:78dvh;overflow:hidden}
#qs[open]{display:flex;flex-direction:column}
#qs::backdrop{background:#05082554}
#qs[open]{animation:qs-in .18s ease-out}
@keyframes qs-in{from{opacity:0;transform:translateY(-7px) scale(.975)}}
#qs button{color:inherit;transform:none;cursor:pointer;background:#fff1;padding:7px 12px;border-radius:12px;font-size:14px}
#qs button:hover{background:#fff2}
#qs .qs-field,#qs .qs-foot,#qs [role=option]{display:flex;align-items:center;gap:14px}
.qs-field{padding:19px 22px;color:var(--accent);border-bottom:1px solid #fff2}
#qs input{width:0;flex:1;outline:none;color:white;font:480 clamp(18px,3vw,26px) Flex,system-ui;cursor:text;padding:0}
#qs input::placeholder{color:#c7cbe0}
#qs-list{padding:0 10px 10px;overflow:auto;overscroll-behavior:contain}
#qs [role=option]{border-radius:15px;padding:10px 13px;cursor:pointer;min-height:58px}
#qs [role=option]:hover{background:#ffffff0d}
#qs [aria-selected=true],#qs [aria-selected=true]:hover{background:#566aa36b;box-shadow:inset 0 0 0 1px #aacbff48}
#qs [aria-selected=true]::after{content:'↵';color:var(--accent);font-size:21px}
.qs-icon{width:38px;height:38px;border-radius:12px;color:white;display:grid;place-items:center;flex:none}
#qs small{font:480 13px Flex,system-ui;letter-spacing:0;color:#c2c9e2;margin-left:auto;text-align:right}
#qs-status{padding:16px 24px 10px;font-size:13px;color:var(--accent)}
.qs-foot{padding:12px 22px;border-top:1px solid #fff2;color:#c2c9e2;font-size:13px;justify-content:space-between}
#qs .qs-empty{padding:18px;text-align:center;color:#c2c9e2}
@media(max-height:620px){#qs{margin-top:3dvh;max-height:93dvh}}
@media(max-width:510px){#qs .qs-field{padding:15px;gap:8px}#qs [role=option]{gap:9px;padding:8px}#qs small{max-width:32%}.qs-foot span:last-child{display:none}}
@media(prefers-reduced-motion:reduce){#qs[open]{animation:none}}
</style>
<dialog id="qs" aria-label="QuickSearch">
 <div class="qs-field">
  <input id="qs-input" role="combobox" aria-label="Rechercher dans Pontis OS" aria-controls="qs-list" aria-autocomplete="list" aria-expanded="true" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="go" placeholder="QuickSearch">
  <button type="button" id="qs-clear" hidden>Effacer</button>
  <button type="button" id="qs-close" aria-label="Fermer QuickSearch">✕</button>
 </div>
 <div role="status" id="qs-status"></div>
 <div role="listbox" aria-label="Résultats" id="qs-list"></div>
 <div class="qs-foot"><span>↑ ↓　Parcourir　　 ↵　Choisir</span><span>Échap　Fermer</span></div>
</dialog>
<script>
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
 for(let id=1;id<labels.length;id++){
  add(labels[id],id>=5?'Application · '+apps[id-5][1]:'Système',id,hints[id],()=>show(id))
 }
 for(const name of ['Documents','Images','Musique','Vidéos','Partage','Bureau']){
  add(name,'Dossier',3,'fichiers',()=>{
   show(3)
   const folder=all('section[data-page="3"] .tile').find(b=>b.textContent.trim()===name)
   folder?.focus({preventScroll:true})
   notice(name+' · dossier de démonstration')
  })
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
 let results=[],selected=0
 const recent=[]
 function choose(i){
  const entry=results[i]
  if(!entry)return
  if(entry.calc){
   field.value=entry.name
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
 function highlight(i){
  if(!results.length)return
  selected=(i+results.length)%results.length
  Array.from(list.children).forEach((el,j)=>el.setAttribute('aria-selected',j===selected))
  const el=list.children[selected]
  field.setAttribute('aria-activedescendant',el.id)
  el.scrollIntoView({block:'nearest'})
 }
 function renderResults(){
  const raw=field.value.trim(),term=normalize(raw)
  clear.hidden=!field.value
  const calc=calculate(raw)
  const rank=e=>normalize(e.name)===term?0:normalize(e.name).startsWith(term)?1:normalize(e.name).includes(term)?2:3
  if(calc!==undefined)results=[{calc:true,name:calc,id:2,icon:'grid-2x2',type:'Calcul · Réutiliser'}]
  else if(term)results=entries.filter(e=>term.split(/\s+/).every(word=>e.terms.includes(word))).sort((a,b)=>rank(a)-rank(b))
  else results=recent.length?recent.slice():[4,2,5,3,0].map(i=>entries[i])
  status.textContent=term?results.length+' résultat'+(results.length>1?'s':''):recent.length?'Récents':'Suggestions'
  list.replaceChildren()
  field.removeAttribute('aria-activedescendant')
  if(!results.length)list.innerHTML='<div class="qs-empty">Essaie « Firefox », « Documents » ou « 24 × 7 ».</div>'
  results.forEach((entry,i)=>{
   const el=document.createElement('div')
   el.id='qs-option-'+i
   el.setAttribute('role','option')
   el.innerHTML='<span class="qs-icon" style="background:#'+colors[entry.id]+'">'+ic(entry.icon,22)+'</span><span></span><small></small>'
   el.children[1].textContent=entry.name
   el.lastChild.textContent=entry.type
   el.onclick=()=>choose(i)
   list.append(el)
  })
  list.scrollTop=0
  highlight(0)
 }
 function open(){
  if(panel.open)return
  field.value=''
  panel.showModal()
  field.focus()
  renderResults()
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
   if(e.key==='Escape'){e.preventDefault();panel.close()}
   if(e.target!==field)return
   if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();highlight(selected+(e.key==='ArrowDown'?1:-1))}
   if(e.key==='Enter'){e.preventDefault();choose(selected)}
  }
 },true)
 if(location.hash==='#quicksearch')open()
 return {open}
})()
</script>
