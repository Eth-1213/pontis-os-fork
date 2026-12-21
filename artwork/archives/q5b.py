from pathlib import Path
f=Path('src/quicksearch.inc')
s=f.read_text()
s=s.replace('quickSearch.open(true)',"quickSearch.open('Apps')")
s=s.replace('margin-left:auto;display:flex;align-items:center;gap:7px;background:#c6cfff1a;min-height:44px','display:flex;align-items:center;gap:7px;min-height:44px')
s=s.replace(' <div id="qs-filters"><div id="qs-tabs" role="group" aria-label="Filtrer la recherche" style="display:flex;gap:6px"></div><button id="qs-apps">Applications</button></div>', ' <div id="qs-filters" role="group" aria-label="Galeries"><button id="qs-apps">Applications</button><button id="qs-files">Fichiers</button></div>')
s=s.replace(" const filters=panel.querySelector('#qs-tabs')"," const files=panel.querySelector('#qs-files')")
s=s.replace("library.insertAdjacentHTML('afterbegin',ic('blocks',18))","library.insertAdjacentHTML('afterbegin',ic('grid-2x2',18))\n files.insertAdjacentHTML('afterbegin',ic('folder',18))")
i=s.index(' let grid=false')
j=s.index(' const recent=',i)
s=s[:i]+""" let results=[],selected=0,tab=null,previousQuery=''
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
"""+s[j:]
s=s[:s.index(' function switchTab(')]+s[s.index(' // Allow one insertion'):]
s=s.replace('  for(const button of filters.children)button.setAttribute(\'aria-pressed\',button.textContent===tab)\n','')
s=s.replace('  previousTab=null\n','')
s=s.replace('function open(appsView=false)','function open(view=null)').replace('switchView(appsView)','switchView(view)')
s=s.replace(" if(location.hash==='#quicksearch'||location.hash==='#apps')open(location.hash==='#apps')"," if(location.hash==='#quicksearch')open()\n if(location.hash==='#apps')open('Apps')\n if(location.hash==='#files')open('Fichiers')")
s=s.replace('#qs.apps','#qs.gallery').replace('if(grid','if(tab').replace('if(!grid)','if(!tab)').replace('icon(entry,grid?','icon(entry,tab?')
s=s.replace("  if(tab)status.textContent=term?'Apps · '+results.length:'Apps'","  if(tab)status.textContent=term?tab+' · '+results.length:tab").replace('Retouche le filtre pour élargir la recherche.','Efface la recherche pour tout afficher.')
s=s.replace("  if(tab)pool.sort((a,b)=>a.name.localeCompare(b.name,'fr'))","  if(tab)pool.sort((a,b)=>Number(b.type==='Dossier')-Number(a.type==='Dossier')||a.name.localeCompare(b.name,'fr'))")
s=s.replace("  span.innerHTML=ic(e.icon,size)","  if(e.icon==='file')span.style.setProperty('--shade','#5965b7')\n  span.innerHTML=ic(e.icon,size)")
s=s.replace('#qs.gallery #qs-list{display:grid;', '#qs.gallery #qs-list{display:grid;').replace('#qs.gallery .qs-empty{grid-column:1/-1}', '#qs.gallery .qs-empty{grid-column:1/-1}\n#qs.gallery .qs-body{max-height:470px}\n#qs.gallery .qs-row{display:grid}\n#qs.gallery [aria-selected=true]::after{display:none}')
s=s.replace("   if(e.key==='Escape'){e.preventDefault();panel.close()}","   if(e.key==='Escape'){e.preventDefault();panel.close();return}")
f.write_text(s)
