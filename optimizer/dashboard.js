const modal=$('dialog'), body=$('dialog .data'), subtitle=$('dialog p')
const escapeText=v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]))
const rows=a=>a.map(([k,v])=>'<div class=row><span>'+escapeText(k)+'</span><b>'+escapeText(v)+'</b></div>').join('')
const fmt=n=>n.toLocaleString('pt-BR',{maximumFractionDigits:1})
const gb=n=>fmt(n/1073741824)+' GB'
const bytes=n=>n>=1073741824?gb(n):n>=1048576?fmt(n/1048576)+' MB':n>=1024?fmt(n/1024)+' KB':n+' B'
const options=a=>a.map(v=>'<option>'+escapeText(v)+'</option>').join('')
const btn=(id,t,primary=false)=>'<button id="'+id+'" class="'+(primary?'primary':'secondary')+'">'+t+'</button>'
const tools=html=>'<div class=tools>'+html+'</div>'
const bind=(id,fn)=>{$('#'+id).onclick=fn}
const series=[[],[],[]]
let pending=false, pageId=0, generation=0
const feedback=document.createElement('small')
feedback.className='feedback'
body.before(feedback)
async function call(action,data=null){
  const response=await window.pywebview.api.request(action,data)
  if(response.error)throw Error(response.error)
  return response.result
}
function plot(j,n,v,d,c,value){
  const a=series[j]
  if(a){a.push(value);if(a.length>14)a.shift()}
  const line=a?Array.from({length:14},(_,i)=>i*7+','+(36-30*a[Math.max(0,i+a.length-14)]/100)).join(' '):''
  $('.grid').innerHTML+='<article class=metric style="--c:'+c+'"><div class=row><i>'+icon(j+10)+'</i>'+n+'</div><strong>'+v+'</strong><small>'+escapeText(d)+'</small>'+(j===3?'':'<svg class=chart viewBox="0 0 91 42" preserveAspectRatio="none"><defs><linearGradient id="g'+j+'" x2="0" y2="1"><stop stop-color="'+c+'" stop-opacity=".32"/><stop offset="1" stop-color="'+c+'" stop-opacity="0"/></linearGradient></defs><polygon points="0,42 '+line+' 91,42" fill="url(#g'+j+')"/><polyline points="'+line+'" fill="none" stroke="'+c+'" stroke-width="2" stroke-linejoin="round"/></svg>')+'</article>'
}
async function update(manual=true){
  if(pending||modal.open)return
  pending=true
  if(manual)refreshLabel('Atualizando…')
  try{
    const {snapshot:s,changes,history,version,prefs}=await call('home')
    appearance(prefs)
    const m=s.memory,d=s.disk,t=Math.floor(s.uptime_seconds/60)
    $('.hero h2').textContent='Memória em '+m.used_percent+'% de uso'
    $('.user small').textContent=s.os
    $('#spec').innerHTML=rows([['Sistema operacional',s.os+' · '+s.version],['Plano de energia',s.active_plan_name],['Memória instalada',gb(m.total_bytes)],['Disco do sistema',d.drive.slice(0,2)+' · '+gb(d.free_bytes)+' livres'],['Ajustes registrados',changes]])
    $('.grid').innerHTML=''
    plot(0,'Processador',Math.round(s.cpu_percent)+'%','Uso atual','#aa89ff',s.cpu_percent)
    plot(1,'Memória',m.used_percent+'%',gb(m.available_bytes)+' disponíveis','#61b4ff',m.used_percent)
    plot(2,'Armazenamento',Math.round(d.used_percent)+'%',gb(d.free_bytes)+' livres','#44dbbc',d.used_percent)
    plot(3,'Tempo ligado',Math.floor(t/60)+'<em> h </em>'+t%60+'<em> min</em>',s.active_plan_name,'#ffb973')
    $('#log').textContent=history.length?[history[0].title,history[0].action,history[0].result].join(' · '):'Nenhuma alteração registrada.'
    $('footer span').textContent='SK Optimizer · v'+version
    $('footer span:last-child').textContent='Atualizado às '+new Date().toLocaleTimeString('pt-BR')
    if(manual)refreshLabel('Atualizado')
  }catch(e){$('#log').textContent=e.message;$('.hero h2').textContent='Leitura indisponível'}
  finally{pending=false;if(manual)setTimeout(()=>refreshLabel('Atualizar dados'),1100)}
}
const titles=['','Uso de memória por programa','Ajustes sugeridos','Perfis de otimização','Fixe uma referência e faça outra medição para comparar.','Programas instalados','Versões instaladas','Programas que iniciam com o Windows','Prévia de arquivos temporários','Alterações salvas para desfazer']
const routes=['','diagnostic','tweaks','profiles','compare','programs','updates','startup','scan','restore']
function show(j){
  $('aside').classList.remove('open')
  if(!j)return window.scrollTo(0,0);if(writing)return
  pageId=j
  $('dialog h2').textContent=names[j]
  subtitle.textContent=titles[j]
  modal.classList.toggle('wide',[2,3,4,5,7,8].includes(j))
  if(!modal.open)modal.showModal()
  modal.scrollTop=0
  loadPage()
}
modal.addEventListener('close',()=>{generation++;if(pageId===8)window.pywebview.api.cancel();pageId=0;update(false)})
async function loadPage(note='',age=7){
  const id=++generation,j=pageId
  feedback.textContent=note
  body.innerHTML='<small>Carregando…</small>'
  try{
    while(pending||writing)await new Promise(r=>setTimeout(r,40))
    if(id!==generation)return
    if(j===8){body.innerHTML=tools(btn('cancel','Cancelar análise'));bind('cancel',()=>window.pywebview.api.cancel())}
    const data=await call(routes[j],j===8?age:null)
    if(id!==generation)return
    render(j,data,age)
  }catch(e){if(id===generation){feedback.textContent=e.message;body.innerHTML=tools(btn('retry','Tentar novamente'));bind('retry',()=>loadPage('',age))}}
}
let writing=false
async function action(name,arg,question,callback){
  if(writing||question&&!confirm(question))return
  const id=generation
  writing=true
  feedback.textContent='Processando…'
  try{
    const result=await call(name,arg)
    if(id===generation){
      feedback.textContent=''
      if(callback)callback(result)
      else loadPage(result)
    }
  }catch(e){if(id===generation)feedback.textContent=e.message}
  finally{writing=false}
}
modal.addEventListener('cancel',e=>{if(writing)e.preventDefault()})
modal.querySelectorAll('button').forEach(b=>b.addEventListener('click',e=>{if(writing)e.stopImmediatePropagation()},true))
function report(){action('report',null,null,n=>feedback.textContent=n)}
function compare(data){
  body.innerHTML=tools(btn('pin','Fixar referência')+btn('sample','Medir agora',true)+btn('report','Exportar diagnóstico'))+
    '<small>Referência → Agora · Diferença</small>'+rows(data.map(([k,a,b,c])=>[k,a+' → '+b+(c==='—'?'':'   ('+c+')')]))
  bind('pin',()=>action('pin',null,null,compare));bind('sample',()=>loadPage());bind('report',report)
}
function profiles(d,j){
  const keys=Object.keys(d.rows).filter(k=>j===3||d.groups['One Click'].includes(k))
  body.innerHTML=(j===3?tools('<select id=group>'+options(Object.keys(d.groups))+'</select>'+btn('choose','Carregar')+btn('clear','Limpar seleção')+btn('import','Importar')+btn('export','Exportar')):'')+
    '<div class=list>'+keys.map(k=>{
      const [state,old,target]=d.rows[k],s=d.specs[k]
      return '<label class=choice><input type=checkbox value="'+k+'" '+(state==='Disponível'?'':'disabled')+'><span>'+escapeText(s.title)+' · '+escapeText(state)+'<small>'+escapeText(s.description)+'<br>'+escapeText(s.values.map(v=>v[1]).join(', '))+' · '+escapeText(old)+' → '+escapeText(target)+'</small></span></label>'
    }).join('')+'</div>'+tools(btn('apply','Revisar e aplicar',true)+btn('backups','Restauração'))+
    '<small>Apenas este usuário. Algumas mudanças aparecem após novo login.</small>'+
    (j===2?tools('<select id=power>'+d.plans.map(p=>'<option value="'+escapeText(p.guid)+'" '+(p.active?'selected':'')+'>'+escapeText(p.name)+'</option>').join('')+'</select>'+btn('plan','Aplicar plano')):'')
  const picked=()=>[...body.querySelectorAll('input:checked')].map(el=>el.value)
  function choose(list){if(!list)return;$('#findPref').value='';$('#cat').selectedIndex=0;$('#state').selectedIndex=0;body.querySelectorAll('input[type=checkbox]').forEach(el=>el.checked=!el.disabled&&list.includes(el.value));$('dialog .list').dispatchEvent(new Event('selectionupdated'));feedback.textContent=picked().length+' marcados · '+(list.length-picked().length)+' indisponíveis'}
  if(j===3){
    catalogTools(d)
    if(gtPick){gtPick=false;$('#group').value='GT • Padrão';$('#findPref').value='';$('#cat').value='GT • Área de trabalho';$('#cat').onchange()}
    bind('choose',()=>choose(d.groups[$('#group').value]));bind('clear',()=>choose([]))
    bind('import',()=>action('load',null,null,choose))
    bind('export',()=>action('export',picked(),null,n=>feedback.textContent=n))
  }else bind('plan',()=>{
    const p=$('#power')
    if(p.value===d.active)return feedback.textContent='Plano já ativo.'
    action('plan',p.value,'Trocar para '+p.selectedOptions[0].textContent+' e salvar o plano anterior?')
  })
  bind('backups',()=>show(9))
  bind('apply',()=>{
    const list=picked()
    if(!list.length)return feedback.textContent='Marque uma preferência disponível.'
    action('apply',list,'Salvar backup e aplicar?\n\n'+list.map(k=>d.specs[k].title+'   '+d.rows[k].slice(1).join(' → ')).join('\n'))
  })
}
function listing(j,data,age){
  const modes=j===5?['Todos','Usuário','PC','Sem editor','Várias versões']:j===7?['Todos','Editáveis','Somente leitura','Desativados','Ativos','Comando repetido']:['Todos','Temporários','Logs','Despejos','Caches','Cópias','Outros']
  body.innerHTML=tools('<input type=search id=query placeholder="Pesquisar…" aria-label="Pesquisar"><select id=filter>'+options(modes)+'</select>'+
    (j===5?'<select id=sort>'+options(['Programa','Editor','Versão','Escopo'])+'</select>'+btn('reverse','↑')+btn('manage','Apps do Windows'):j===8?'<select id=age>'+options([7,14,30,60,90].map(x=>x+' dias'))+'</select>':'')+btn('reload','Atualizar'))+
    '<small id=summary></small><div class=list></div>'+(j===8?tools(btn('remove','Excluir selecionados',true))+'<small>Até 2.000 arquivos mais antigos que o período escolhido. A exclusão é permanente.</small>':'')
  const groupBy=(key)=>{const grouped=new Map();for(const item of data){const name=key(item);grouped.set(name,(grouped.get(name)||0)+1)}return grouped}
  const versions=new Map()
  if(j===5)for(const [n,p,v] of data){const key=n+' | '+p;if(!versions.has(key))versions.set(key,new Set());if(v)versions.get(key).add(v)}
  const commands=j===7?groupBy(e=>e.command.toLowerCase().trim()):new Map()
  $('#summary').insertAdjacentHTML('beforebegin',tools(
    (j===8?'<select id=minSize>'+options(['Todo tamanho','≥ 1 MB','≥ 10 MB','≥ 100 MB','≥ 1 GB'])+'</select><select id=fileOrder>'+options(['Maiores','Menores','Nome','Tipo'])+'</select>'+btn('totals','Totais por tipo'):'')+
    btn('exportList',j===8?'Exportar resumo':'Exportar lista completa'))+'<div id=totalsBody></div>')
  bind('exportList',()=>action(({5:'inventory_export',7:'startup_export',8:'clean_export'})[j],null,null,n=>feedback.textContent=n))
  if(j===8){
    const totals=new Map()
    for(const f of data)totals.set(f.group,(totals.get(f.group)||0)+f.size)
    bind('totals',()=>{const el=$('#totalsBody');el.innerHTML=el.innerHTML?'':rows([...totals].sort((a,b)=>b[1]-a[1]).map(([k,v])=>[k,bytes(v)]))||'<small>Sem arquivos.</small>'})
  }
  let direction=1
  const selected=new Set()
  function drawList(){
    const q=$('#query').value.toLocaleLowerCase(),mode=$('#filter').value
    const items=data.filter(e=>{
      const text=j===5?e.join(' '):j===7?e.name+' '+e.command:e.path
      if(!text.toLocaleLowerCase().includes(q))return false
      if(j===8&&e.size<[0,1,10,100,1024][$('#minSize').selectedIndex]*1048576)return false
      if(mode==='Todos')return true
      if(mode==='Sem editor')return !e[1]
      if(mode==='Várias versões')return versions.get(e[0]+' | '+e[1]).size>1
      if(mode==='Ativos')return e.enabled
      if(mode==='Comando repetido')return !!e.command&&commands.get(e.command.toLowerCase().trim())>1
      if(j===5)return e[3]===mode
      if(j===7)return mode==='Desativados'?!e.enabled:mode==='Editáveis'?e.manageable:!e.manageable
      return e.group===mode
    })
    $('#summary').textContent=items.length+' de '+data.length+' itens'
    const list=$('dialog .list')
    if(j===5){
      const k=$('#sort').selectedIndex
      items.sort((a,b)=>direction*a[k].localeCompare(b[k],'pt-BR',{numeric:true}))
      list.innerHTML=rows(items.map(([n,p,v,s])=>[n,[p,v,s].filter(Boolean).join(' · ')]))
    }else if(j===7){
      list.innerHTML=items.map((e,i)=>'<div class=row><span>'+escapeText(e.name)+'<small>'+escapeText(e.scope)+' · '+(e.enabled?'Ativado':'Desativado')+'<br>'+escapeText(e.command)+'</small></span>'+(e.manageable?btn('entry'+i,e.enabled?'Desativar':'Reativar'):'<small>Somente leitura</small>')+'</div>').join('')
      items.forEach((e,i)=>{if(e.manageable)bind('entry'+i,()=>action(e.enabled?'disable':'enable',e.id,(e.enabled?'Desativar ':'Reativar ')+e.name+' na inicialização?'))})
    }else{
      const order=$('#fileOrder').selectedIndex
      items.sort((a,b)=>order===0?b.size-a.size:order===1?a.size-b.size:order===2?a.path.localeCompare(b.path):a.group.localeCompare(b.group))
      selected.clear()
      const total=items.reduce((a,f)=>a+f.size,0)
      function summary(){
        const sum=items.reduce((a,f)=>a+(selected.has(f.index)?f.size:0),0)
        $('#summary').textContent=items.length+' arquivos · '+bytes(total)+' / '+selected.size+' selecionados · '+bytes(sum)
      }
      list.innerHTML=items.map(f=>'<label class=choice><input type=checkbox value="'+f.index+'"><span>'+escapeText(f.path)+'<small>'+escapeText(f.group)+' · '+f.modified+' · '+bytes(f.size)+'</small></span></label>').join('')
      list.onchange=e=>{const n=Number(e.target.value);if(e.target.checked)selected.add(n);else selected.delete(n);summary()}
      summary()
    }
    if(!items.length)list.innerHTML='<small>Nenhum item encontrado.</small>'
  }
  $('#query').oninput=drawList;$('#filter').onchange=drawList
  bind('reload',()=>loadPage('',age))
  if(j===5){
    $('#sort').onchange=drawList
    bind('reverse',()=>{direction*=-1;$('#reverse').textContent=direction===1?'↑':'↓';drawList()})
    bind('manage',()=>action('settings',null,null,n=>feedback.textContent=n))
  }
  if(j===8){
    $('#minSize').onchange=drawList
    $('#fileOrder').onchange=drawList
    $('#age').value=age+' dias';$('#age').onchange=e=>loadPage('',parseInt(e.target.value))
    bind('remove',()=>{
      if(!selected.size)return feedback.textContent='Selecione arquivos na prévia.'
      const sum=[...selected].reduce((a,i)=>a+data[i].size,0)
      action('remove',[...selected],'Excluir permanentemente '+selected.size+' arquivos ('+bytes(sum)+')? Esta ação não pode ser desfeita.',n=>loadPage(n,age))
    })
  }
  drawList()
}
function render(j,d,age){
  if(j===1){
    body.innerHTML='<div class=list>'+rows(d.usage)+'</div><small>Memória residente por nome de processo. Pode incluir memória compartilhada.</small><h2 style="margin-top:16px">Verificações</h2>'+rows(d.checks.map(c=>[c.title,c.detail+' '+c.action]))+tools(btn('report','Exportar diagnóstico'))
    bind('report',report)
  }else if(j===2||j===3)profiles(d,j)
  else if(j===4)compare(d)
  else if([5,7,8].includes(j))listing(j,d,age)
  else if(j===6){
    body.innerHTML=rows([['SK Optimizer',d],['Windows',$('.user small').textContent]])+tools(btn('check','Verificar atualizações',true))
    bind('check',()=>action('check',null,null,u=>{
      feedback.textContent=u.available?'Disponível • '+u.latest_version:'Você está na versão mais recente.'
      if(u.available&&!$('#install')){
        body.insertAdjacentHTML('beforeend',tools(btn('install','Instalar atualização')))
        bind('install',()=>action('install',null,'Baixar, verificar e instalar a versão '+u.latest_version+'? O aplicativo será reiniciado.'))
      }
    }))
  }else if(j===9){
    body.innerHTML=d.length?'<div class=list>'+d.map((e,i)=>'<div class=row><span>'+escapeText(e.title)+'</span>'+btn('undo'+i,'Restaurar')+'</div>').join('')+'</div>'+tools(btn('all','Restaurar tudo')):'<small>Nenhum ajuste registrado para desfazer.</small>'
    d.forEach((e,i)=>bind('undo'+i,()=>action('undo',e.id,'Restaurar '+e.title+' para o estado salvo?')))
    if(d.length)bind('all',()=>action('undo',null,'Restaurar todos os ajustes salvos? Arquivos excluídos não serão recuperados.'))
  }
}
window.addEventListener('pywebviewready',()=>{update(false);setInterval(()=>{if(!document.hidden)update(false)},8000)},{once:true})
document.addEventListener('dragover',e=>e.preventDefault())
document.addEventListener('drop',e=>e.preventDefault())

const extraTitles={suite:'Central de ferramentas',maximum:'Desempenho máximo',optional:'Aplicativos opcionais',quick:'One Click',quick_preview:'Prévia do One Click',monitor:'Monitor de recursos',journal:'Histórico de atividade'}
let sessionFavorites=new Set(), monitorTimer=null
function extra(name){
  if(writing)return
  clearTimeout(monitorTimer)
  const token=++generation
  pageId=-1
  modal.classList.add('wide')
  $('dialog h2').textContent=extraTitles[name]
  subtitle.textContent=name==='quick'?'Salvando o estado anterior e verificando cada ajuste…':'Consultando dados locais…'
  feedback.textContent=''
  body.innerHTML='<div class=reading></div>'
  if(!modal.open)modal.showModal()
  modal.scrollTop=0
  async function execute(){
    if(name==='quick')writing=true
    try{
      while(pending)await new Promise(r=>setTimeout(r,40))
      if(token!==generation)return
      const d=await call(name)
      if(token!==generation)return
      if(name==='suite')renderSuite(d)
      if(name==='maximum')renderMaximum(d)
      if(name==='optional')renderOptional(d)
      if(name==='monitor')renderMonitor(d)
      if(name==='journal')renderJournal(d)
      if(name==='quick_preview')renderPlan(d)
      if(name==='quick')renderBatch(d)
    }catch(e){if(token===generation){body.innerHTML='';subtitle.textContent=e.message}}
    finally{if(name==='quick')writing=false}
  }
  execute()
}
function quickControls(d){
  if($('#quickUndo'))bind('quickUndo',()=>action('quick_undo',null,'Restaurar apenas o último lote do One Click? Valores modificados depois serão preservados.',lines=>{
    subtitle.textContent='Resultado da restauração'
    body.innerHTML='<small>'+escapeText(lines.join('\n'))+'</small>'+tools(btn('reviewAgain','Ver estado atual'))
    bind('reviewAgain',()=>extra('quick_preview'))
  }))
  if($('#saveBatch'))bind('saveBatch',()=>action('quick_export',null,null,n=>feedback.textContent=n))
}
function renderPlan(d){
  const ready=d.items.filter(i=>i[1]==='Disponível').length
  subtitle.textContent=ready+' de '+d.items.length+' ajustes disponíveis para o usuário atual. Arquivos e programas ficam intactos.'
  body.innerHTML=tools(btn('goNow','Otimizar agora',true)+(d.undo?btn('quickUndo','Desfazer último lote'):'')+(d.last.time?btn('lastBatch','Último relatório'):''))+
    '<div class=list>'+rows(d.items.map(([title,state,prev,next])=>[title,state==='Disponível'?prev+' → '+next:state]))+'</div><small>Os efeitos visuais podem exigir novo login. A prévia não altera o Windows.</small>'
  bind('goNow',()=>extra('quick'))
  if($('#lastBatch'))bind('lastBatch',()=>renderBatch({...d.last,undo:d.undo}))
  quickControls(d)
}
function renderBatch(d){
  subtitle.textContent=d.status+' · '+d.time.replace('T',' ')+' · '+(d.seconds??0)+' s'
  body.innerHTML=tools((d.undo?btn('quickUndo','Desfazer último lote'):'')+btn('saveBatch','Exportar resultado')+btn('seeBackups','Restauração'))+
    '<div class=list>'+rows(d.items.map(i=>[i.title,i.state==='Aplicado'?i.before+' → '+i.target+' · Aplicado':i.state]))+'</div>'+
    '<small>'+escapeText(d.rollback.join('\n')||'Algumas preferências entram em vigor após sair e entrar novamente no Windows.')+'</small>'
  bind('seeBackups',()=>show(9))
  quickControls(d)
}
function renderJournal(d){
  subtitle.textContent='Até 200 eventos salvos neste computador.'
  body.innerHTML=tools('<input id=term type=search placeholder="Pesquisar atividade"><select id=eventType>'+options(['Todos',...new Set(d.map(a=>a.action))])+'</select>'+btn('logSave','Exportar JSON'))+'<small id=count></small><div class=list></div>'
  function draw(){
    const events=d.filter(e=>($('#eventType').value==='Todos'||$('#eventType').value===e.action)&&[e.title,e.result,e.time].join(' ').toLowerCase().includes($('#term').value.toLowerCase()))
    $('#count').textContent=events.length+' eventos'
    $('dialog .list').innerHTML=events.map(e=>'<div class=row><span>'+escapeText(e.title)+'<small>'+escapeText(e.time.replace('T',' '))+'</small></span><b>'+escapeText(e.action)+'<small>'+escapeText(e.result)+'</small></b></div>').join('')||'<small>Nenhum evento encontrado.</small>'
  }
  $('#term').oninput=draw;$('#eventType').onchange=draw;draw()
  bind('logSave',()=>action('export_log',null,null,n=>feedback.textContent=n))
}
function renderMonitor(data){
  subtitle.textContent='Leituras do Windows • Nenhum processo será encerrado.'
  body.innerHTML=tools('<select id=tab>'+options(['Processos','CPU e memória','Discos','Energia'])+'</select>'+btn('readMonitor','Medir agora')+btn('automatic','Automático · desligado'))+
    '<div id=processTools class=tools><input id=procQuery type=search placeholder="Nome ou PID"><select id=procSort>'+options(['Maior memória','Mais threads','Nome','PID'])+'</select></div><small id=readTime></small><div class=list></div>'
  const id=generation
  let auto=false,busy=false,stamp=new Date(),delta=[]
  function paint(){
    const tab=$('#tab').selectedIndex,d=data
    $('#readTime').textContent='Amostra das '+stamp.toLocaleTimeString('pt-BR')
    $('#processTools').style.display=tab?'none':'flex'
    let html=''
    if(tab===0){
      const q=$('#procQuery').value.toLowerCase(), sort=$('#procSort').selectedIndex
      const a=d.processes.filter(p=>(p[0]+' '+p[1]).toLowerCase().includes(q))
      a.sort((x,y)=>[y[2]-x[2],y[3]-x[3],x[0].localeCompare(y[0]),x[1]-y[1]][sort])
      html='<small>'+a.length+' processos · memória residente pode ser compartilhada</small>'+rows(a.map(p=>[p[0]+' · PID '+p[1],bytes(p[2])+' · '+p[3]+' threads']))
    }else if(tab===1){
      html=rows([['Processador',d.cpu_name],['Núcleos físicos',d.physical??'—'],['Processadores lógicos',d.cpu.length],['Memória disponível',gb(d.ram[0])+' / '+gb(d.ram[1])],['Paginação em uso',bytes(d.swap[0])+' / '+bytes(d.swap[1])]])+
        '<div class=cores>'+d.cpu.map((v,i)=>'<div>CPU '+i+' · '+fmt(v)+'%<progress max=100 value="'+v+'"></progress></div>').join('')+'</div>'
    }else if(tab===2){
      html=rows(d.drives.map(([name,fs,total,free,p])=>[name+' · '+fs,gb(free)+' livres de '+gb(total)+' · '+fmt(p)+'% ocupado']))+
        (d.io?rows([['Leitura acumulada',bytes(d.io[0])],['Gravação acumulada',bytes(d.io[1])],['Ritmo de leitura',delta.length?bytes(delta[0])+'/s':'Meça novamente'],['Ritmo de gravação',delta.length?bytes(delta[1])+'/s':'Meça novamente']]):'<small>Contadores indisponíveis.</small>')
    }else{
      html=rows([['Última inicialização',d.boot],['Bateria',d.battery?fmt(d.battery[0])+'%':'Não detectada'],['Alimentação',d.battery?(d.battery[1]?'Conectado à tomada':'Bateria'):'—'],['Autonomia estimada',d.battery&&d.battery[2]>=0?Math.round(d.battery[2]/60)+' min':'Indisponível']])
    }
    $('dialog .list').innerHTML=html
  }
  async function refresh(){
    if(id!==generation||busy)return
    busy=true
    try{
      const next=await call('monitor')
      if(id!==generation)return
      const now=new Date()
      if(next.io&&data.io)delta=next.io.map((v,i)=>Math.max(0,Math.round((v-data.io[i])*1000/Math.max(1,now-stamp))))
      stamp=now;data=next;paint()
    }catch(e){if(id===generation)feedback.textContent=e.message}
    finally{busy=false;if(auto&&id===generation){clearTimeout(monitorTimer);monitorTimer=setTimeout(refresh,4000)}}
  }
  $('#tab').onchange=paint;$('#procQuery').oninput=paint;$('#procSort').onchange=paint
  bind('readMonitor',refresh)
  bind('automatic',()=>{auto=!auto;clearTimeout(monitorTimer);$('#automatic').textContent='Automático · '+(auto?'4 s':'desligado');if(auto)refresh()})
  paint()
}
function catalogTools(d){
  const area=$('dialog .list')
  area.insertAdjacentHTML('beforebegin',tools('<input id=findPref type=search placeholder="Buscar ajuste ou valor"><select id=cat>'+options(['Categorias',...new Set(Object.values(d.categories))])+'</select><select id=state>'+options(['Estados','Disponível','Salvo','Já configurado','Divergente','Incompatível','Marcados','Favoritos'])+'</select>')+
    tools(btn('markVisible','Marcar visíveis')+btn('invert','Inverter visíveis')+btn('favorite','Favoritar seleção')+btn('clearFav','Limpar favoritos')+'<small id=stats></small>'))
  const all=[...area.querySelectorAll('.choice')]
  function filter(){
    let visible=0
    const q=$('#findPref').value.toLowerCase(),c=$('#cat').value,s=$('#state').value
    for(const label of all){
      const el=label.querySelector('input'),k=el.value
      const ok=(c==='Categorias'||d.categories[k]===c)&&(s==='Estados'||s===d.rows[k][0]||(s==='Marcados'&&el.checked)||(s==='Favoritos'&&sessionFavorites.has(k)))&&label.textContent.toLowerCase().includes(q)
      label.style.display=ok?'flex':'none'
      if(ok)visible++
    }
    $('#stats').textContent=visible+' visíveis · '+area.querySelectorAll(':checked').length+' marcados'
  }
  const each=fn=>{for(const l of all){const e=l.querySelector('input');if(!e.disabled&&l.style.display!=='none')fn(e)}filter()}
  bind('markVisible',()=>each(e=>e.checked=true))
  bind('invert',()=>each(e=>e.checked=!e.checked))
  bind('favorite',()=>{area.querySelectorAll(':checked').forEach(e=>sessionFavorites.add(e.value));feedback.textContent=sessionFavorites.size+' favoritos nesta sessão.';filter()})
  bind('clearFav',()=>{sessionFavorites.clear();filter()})
  $('#findPref').oninput=filter;$('#cat').onchange=filter;$('#state').onchange=filter;area.onchange=filter
  area.addEventListener('selectionupdated',filter);filter()
}
bind('oneClick',()=>extra('quick'))
bind('previewQuick',()=>extra('quick_preview'))
bind('resource',()=>extra('monitor'))
bind('journal',()=>extra('journal'))

bind('maximum',()=>extra('maximum'))
function renderMaximum(d){
  const count=d.items.filter(i=>i[1]==='Disponível').length
  subtitle.textContent=count+' de '+d.items.length+' ajustes disponíveis para o usuário atual.'
  body.innerHTML='<div class=maxNotice>Reduz efeitos e sugestões, troca miniaturas por ícones e desativa gravações da Game Bar. Alguns efeitos exigem novo login.</div>'+
    tools(btn('applyMax','Aplicar ajustes ('+count+')',true)+(d.undo?btn('undoMax','Desfazer último lote'):'')+(d.last.time?btn('lastMax','Último relatório'):''))+
    '<div class="list maxItems">'+d.items.map(([title,state,previous,target],i)=>'<div class=row><span>'+escapeText(title)+'<small>'+escapeText(d.effects[i])+'</small></span><b>'+escapeText(state==='Disponível'?previous+' → '+target:state)+'</b></div>').join('')+'</div>'+
    '<h3 style="margin-top:16px">Revisar separadamente</h3><small>Os ajustes acima não desinstalam apps, não apagam arquivos e não alteram serviços ou proteções do Windows.</small>'+
    tools(btn('optional','Remover apps opcionais')+btn('startupMax','Inicialização')+btn('cleanMax','Temporários')+btn('compareMax','Comparar'))
  $('#applyMax').disabled=count===0
  bind('optional',()=>extra('optional'))
  bind('startupMax',()=>show(7));bind('cleanMax',()=>show(8));bind('compareMax',()=>show(4))
  bind('applyMax',()=>action('max_apply',null,'Aplicar até '+count+' ajustes de desempenho? As mudanças podem afetar miniaturas, efeitos visuais e gravação de clipes. Será salvo um backup por ajuste.',renderMaxResult))
  if($('#lastMax'))bind('lastMax',()=>renderMaxResult(d.last))
  if($('#undoMax'))bind('undoMax',()=>action('max_undo',null,'Restaurar o último lote de Desempenho máximo? Aplicativos desinstalados não serão reinstalados.',lines=>{
    subtitle.textContent='Resultado da restauração'
    body.innerHTML='<div class=list><small>'+escapeText(lines.join('\n'))+'</small></div>'+tools(btn('returnMax','Voltar aos ajustes'))
    bind('returnMax',()=>extra('maximum'))
  }))
}
function renderMaxResult(d){
  subtitle.textContent=d.status+' · '+d.time.replace('T',' ')
  body.innerHTML='<div class=list>'+rows(d.items.map(i=>[i.title,i.state==='Aplicado'?i.before+' → '+i.target+' · Aplicado':i.state]))+'</div><small>'+
    escapeText(d.rollback.join('\n')||'Alguns efeitos só aparecem após novo login.')+'</small>'+
    tools(btn('returnMax','Voltar aos ajustes')+btn('saveMax','Exportar relatório')+btn('cmp','Comparar'))
  bind('returnMax',()=>extra('maximum'))
  bind('saveMax',()=>action('max_export',null,null,n=>feedback.textContent=n))
  bind('cmp',()=>show(4))
}
function renderOptional(d){
  subtitle.textContent='Aplicativos da Microsoft Store que podem ser removidos apenas desta conta.'
  body.innerHTML='<div class=maxNotice>A desinstalação pode apagar dados locais do aplicativo. A restauração de ajustes não reinstala apps nem recupera esses dados. Salve o que precisar antes de continuar.</div>'+
    '<div class=list>'+(d.map(([k,name],index)=>'<label class=choice><input type=checkbox class=optionalItem value="'+index+'"><span>'+escapeText(name)+'<small>'+escapeText(k)+'</small></span></label>').join('')||'<small>Nenhum dos aplicativos opcionais da lista foi encontrado.</small>')+'</div>'+
    tools((d.length?btn('uninstall','Desinstalar (0)'):'')+btn('returnMax','Voltar aos ajustes')+btn('osApps','Apps do Windows'))+
    '<small>Para reinstalar um aplicativo, procure-o na Microsoft Store. A disponibilidade pode mudar.</small>'
  bind('returnMax',()=>extra('maximum'))
  bind('osApps',()=>action('settings',null,null,n=>feedback.textContent=n))
  if(!d.length)return
  const picked=()=>[...body.querySelectorAll('.optionalItem:checked')].map(el=>d[Number(el.value)])
  const refresh=()=>{$('#uninstall').disabled=!picked().length;$('#uninstall').textContent='Desinstalar ('+picked().length+')'}
  $('dialog .list').onchange=refresh;refresh()
  bind('uninstall',()=>{
    const list=picked()
    if(!list.length)return
    const question='Desinstalar da sua conta?\n\n'+list.map(i=>'• '+i[1]).join('\n')+'\n\nDados locais podem ser perdidos. Esta ação não pode ser desfeita pelo SK Optimizer.'
    action('remove_optional',list.map(i=>i[0]),question,results=>{
      subtitle.textContent='Resultado por aplicativo'
      body.innerHTML='<div class=list>'+rows(results)+'</div>'+tools(btn('reloadApps','Atualizar lista')+btn('returnMax','Voltar aos ajustes'))
      bind('reloadApps',()=>extra('optional'));bind('returnMax',()=>extra('maximum'))
    })
  })
}
