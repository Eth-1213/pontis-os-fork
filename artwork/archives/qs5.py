from pathlib import Path
f=Path('src/quicksearch.inc')
s=f.read_text().replace('</style>','''#qs #qs-apps{margin-left:auto;display:flex;align-items:center;gap:7px;background:#c6cfff1a;min-height:44px}
#qs #qs-back{color:var(--accent);padding:8px;min-height:44px}
#qs.apps #qs-filters,#qs.apps #qs-apps{display:none}
#qs.apps #qs-list{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;padding:4px 16px 18px}
#qs.apps #qs-status{font-weight:700;color:white;font-size:21px;padding:8px 24px 16px}
#qs.apps [role=option]{flex-direction:column;padding:16px 4px;gap:10px;font-size:15px}
#qs.apps [role=option]::after{display:none}
#qs.apps .qs-name{max-width:100%}
#qs.apps .qs-icon{width:64px;height:64px;border-radius:19px}
#qs.apps .qs-empty{grid-column:1/-1}
@media(max-width:520px){
 #qs.apps #qs-list{grid-template-columns:repeat(3,minmax(0,1fr));gap:4px;padding:4px 8px 12px}
 #qs.apps .qs-icon{width:52px;height:52px;border-radius:16px}
 #qs.apps [role=option]{font-size:13px}
 #qs #qs-apps,#qs-filters button{padding:8px;font-size:13px}
 #qs-filters{gap:4px}
 #qs #qs-apps svg{display:none}
 #qs.apps .qs-field>svg{display:none}
}
</style>''')
s=s.replace('<div id="qs-filters" role="group" aria-label="Filtrer la recherche"></div>', '''<div id="qs-filters"><div id="qs-tabs" role="group" aria-label="Filtrer la recherche" style="display:flex;gap:6px"></div><button id="qs-apps">Applications</button></div>''')
s=s.replace('function openSearch()', 'function openApps(){quickSearch.open(true)}\nfunction openSearch()')
s=s.replace('for(let id=1;id<labels.length;id++)','for(let id=3;id<labels.length;id++)')
s=s.replace(" const filters=panel.querySelector('#qs-filters')",""" const filters=panel.querySelector('#qs-tabs')
 const library=panel.querySelector('#qs-apps')
 const back=document.createElement('button')
 back.id='qs-back'
 back.setAttribute('aria-label','Retour à QuickSearch')
 back.textContent='←'
 back.hidden=true
 field.parentElement.prepend(back)
 library.insertAdjacentHTML('afterbegin',ic('blocks',18))
 let grid=false,previousQuery='',previousTab=null
 function switchView(appsView){
  grid=appsView
  if(grid){
   previousQuery=field.value
   previousTab=tab
  }
  field.value=grid?'':previousQuery
  tab=grid?'Apps':previousTab
  panel.classList.toggle('apps',grid)
  panel.setAttribute('aria-label',grid?'Apps':'QuickSearch')
  field.placeholder=grid?'Rechercher une app':'QuickSearch'
  field.setAttribute('aria-label',field.placeholder)
  back.hidden=!grid
  renderResults()
  field.focus()
 }
 library.onclick=()=>switchView(true)
 back.onclick=()=>switchView(false)""")
s=s.replace("  const pool=entries.filter(e=>!tab||e.group===tab)","""  const pool=entries.filter(e=>!tab||e.group===tab)
  if(grid)pool.sort((a,b)=>a.name.localeCompare(b.name,'fr'))""")
s=s.replace('[4,2,5,3,0].map(i=>entries[i])', '[5,3,6,4,7].map(id=>entries.find(e=>e.id===id))')
s=s.replace('  list.replaceChildren()',"""  if(grid)status.textContent=term?'Apps · '+results.length:'Apps'
  list.replaceChildren()""")
s=s.replace('   el.append(icon(entry,22),name,type)','''   el.append(icon(entry,grid?34:22),name)
   if(!grid)el.append(type)''').replace('   addStar(entry,row)','   if(!grid)addStar(entry,row)')
s=s.replace(' function open(){',' function open(appsView=false){').replace("  tab=null\n  field.value=''","  previousTab=null\n  previousQuery=''").replace('  resizePanel()\n  field.focus()\n  renderResults()','  resizePanel()\n  switchView(appsView)')
s=s.replace("   if(e.key==='ArrowDown'||e.key==='ArrowUp')", """   if(grid&&e.key.startsWith('Arrow')&&(!field.value||['ArrowDown','ArrowUp'].includes(e.key))){
    const columns=getComputedStyle(list).gridTemplateColumns.split(' ').length
    e.preventDefault()
    highlight(selected+({ArrowDown:columns,ArrowUp:-columns,ArrowRight:1,ArrowLeft:-1}[e.key]))
    return
   }
   if(e.key==='ArrowDown'||e.key==='ArrowUp')""")
s=s.replace(" if(location.hash==='#quicksearch')open()", " if(location.hash==='#quicksearch'||location.hash==='#apps')open(location.hash==='#apps')")
f.write_text(s)
