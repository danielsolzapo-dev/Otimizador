// The interface only sends keys into the built-in catalogs.
const gtSelected=new Set()
let gtTab='apps',gtEngine='winget',gtKnown=null,gtLoaded=false
function appearance(p={}){
  const mode=p.theme||'dark'
  document.body.classList.toggle('lightGT',mode==='light'||(mode==='auto'&&matchMedia('(prefers-color-scheme: light)').matches))
  document.body.style.zoom=Math.max(85,Math.min(125,Number(p.size)||100))/100
}
bind('gtOpen',()=>{gtTab='apps';$('aside').classList.remove('open');extra('suite')})
function renderSuite(d){
  const tabs={apps:'Aplicativos',tools:'Windows',repair:'Manutenção',audit:'Inspeção',media:'Mídia ISO',appearance:'Aparência'}
  if(!gtLoaded&&!d.managers.winget&&d.managers.choco)gtEngine='choco'
  gtLoaded=true
  body.innerHTML=tools(Object.entries(tabs).map(([k,t])=>btn('gt_'+k,t)).join(''))+'<section id=gtView></section>'
  const view=$('#gtView')
  const note=n=>{feedback.textContent=n}
  function open(k){
    if(writing)return
    gtTab=k
    note('')
    modal.scrollTop=0
    for(const key in tabs)$('#gt_'+key).className=k===key?'primary':'secondary'
    if(k==='apps')apps()
    if(k==='tools')toolsView(false)
    if(k==='repair')toolsView(true)
    if(k==='audit')auditView()
    if(k==='appearance')styleView()
    if(k==='media')mediaView()
  }
  function apps(){
    subtitle.textContent='Escolha os aplicativos, confira o gerenciador e revise o lote antes de continuar.'
    const cats=[...new Set(Object.values(d.apps).map(a=>a.category))].sort()
    const types=['Todas as categorias',...cats]
    view.innerHTML=tools('<input id=gq type=search placeholder="Nome, pacote ou descrição"><select id=gc>'+options(types)+'</select><select id=gm><option value=winget>WinGet</option><option value=choco>Chocolatey</option></select>')+
    tools(btn('gInstalled','Detectar instalados')+btn('gSelected','Só seleção')+btn('gClear','Limpar')+btn('gImport','Importar')+btn('gExport','Exportar'))+
    '<small id=gState></small><div class="list package-list"></div>'+
    tools(btn('gInstall','Instalar',true)+btn('gUpdate','Atualizar')+btn('gAll','Atualizar catálogo instalado')+btn('gRemove','Desinstalar')+btn('gStore','Apps opcionais'))+
    '<small>Instalações de terceiros podem pedir autorização do Windows. Confira os IDs e termos do fornecedor. Até 40 instalações ou remoções por lote.</small>'
    const list=$('.package-list'), entries=Object.entries(d.apps).sort((a,b)=>a[1].content.localeCompare(b[1].content))
    let chosen=false,installedOnly=false
    $('#gm').value=gtEngine
    function draw(){
      const text=$('#gq').value.toLowerCase(),category=$('#gc').value
      const shown=entries.filter(([k,a])=>(!chosen||gtSelected.has(k))&&(!installedOnly||gtKnown?.includes(k))&&
        (category===types[0]||a.category===category)&&[a.content,a.description,a.winget,a.choco].join(' ').toLowerCase().includes(text))
      list.innerHTML=shown.map(([key,a])=>'<label class="choice package-row"><input type=checkbox value="'+escapeText(key)+'" '+(gtSelected.has(key)?'checked':'')+'><span>'+escapeText(a.content)+'<small>'+escapeText(a[gtEngine]||'Indisponível para este gerenciador')+' · '+escapeText(a.category)+(gtKnown?.includes(key)?' · Instalado':'')+'</small></span><span class=gtDesc>'+escapeText(a.description)+'</span></label>').join('')||'<small>Nenhum aplicativo corresponde à busca.</small>'
      $('#gState').textContent=shown.length+' de '+entries.length+' • '+gtSelected.size+' selecionados • '+(d.managers[gtEngine]?'Gerenciador detectado':'Gerenciador ausente. Consulte Windows.')
      $('#gSelected').textContent=chosen?'Ver catálogo':'Só seleção'
      $('#gInstalled').textContent=installedOnly?'Mostrar todos':'Detectar instalados'
    }
    list.onchange=e=>{const z=e.target;z.checked?gtSelected.add(z.value):gtSelected.delete(z.value);const top=list.scrollTop;draw();list.scrollTop=top}
    $('#gq').oninput=draw;$('#gc').onchange=draw
    $('#gm').onchange=e=>{gtEngine=e.target.value;gtKnown=null;installedOnly=false;draw()}
    bind('gClear',()=>{gtSelected.clear();chosen=false;draw()})
    bind('gSelected',()=>{chosen=!chosen;draw()})
    bind('gStore',()=>extra('optional'))
    bind('gInstalled',()=>{
      if(installedOnly){installedOnly=false;draw();return}
      action('pkg_installed',gtEngine,null,ids=>{gtKnown=ids;installedOnly=true;chosen=false;draw()})
    })
    bind('gImport',()=>action('pkg_load',null,null,keys=>{if(keys){gtSelected.clear();keys.forEach(k=>gtSelected.add(k));chosen=true;installedOnly=false;$('#gc').selectedIndex=0;$('#gq').value='';draw()}}))
    bind('gExport',()=>action('pkg_save',[...gtSelected],null,note))
    function run(op){
      const keys=[...gtSelected],engine=gtEngine
      if(keys.length<1||(keys.length>40&&op!=='upgrade'))return note('Selecione de 1 a 40 apps para executar o lote.')
      if(!d.managers[engine])return note('Gerenciador não instalado. Consulte Windows.')
      const missing=keys.filter(k=>!d.apps[k][engine])
      if(missing.length)return note('Sem pacote neste gerenciador: '+missing.map(k=>d.apps[k].content).join(', '))
      const verb={install:'Instalar',upgrade:'Atualizar',uninstall:'Desinstalar'}[op]
      const question=verb+' com '+engine+'?\n\n'+keys.map(k=>d.apps[k].content+' • '+d.apps[k][engine]).join('\n')+
        (op==='uninstall'?'\n\nA remoção pode apagar dados locais.':'\n\nO gerenciador usará fontes de terceiros. Os instaladores podem exigir permissões.' )+
        (engine==='choco'?'\nChocolatey executará o lote com confirmação automática dos pacotes e dependências.':'')
      action('pkg',{keys,engine,op},question,results=>{
        gtKnown=null
        subtitle.textContent='Resultado por aplicativo'
        view.innerHTML='<div class=list>'+rows(results)+'</div>'+tools(btn('backApps','Voltar ao catálogo'))
        bind('backApps',()=>open('apps'))
      })
    }
    bind('gAll',()=>action('pkg_installed',gtEngine,null,ids=>{
      if(!ids.length)return note('Nenhum aplicativo do catálogo foi identificado pelo gerenciador.')
      gtSelected.clear();ids.forEach(k=>gtSelected.add(k));chosen=true;installedOnly=false;$('#gq').value='';$('#gc').selectedIndex=0;draw()
      note(ids.length+' aplicativos encontrados. Confira a seleção e pressione Atualizar para confirmar.')
    }))
    bind('gInstall',()=>run('install'));bind('gUpdate',()=>run('upgrade'));bind('gRemove',()=>run('uninstall'))
    draw()
  }
  function toolsView(admin){
    subtitle.textContent=admin?'Ações separadas do One Click. Algumas exigem administrador ou reinicialização e não têm reversão pelo SK.':'Atalhos nativos, perfis do GTweaks e gerenciamento de programas.'
    const items=admin?[...d.admin,'Criar plano Desempenho Supremo','Remover plano criado pelo SK']:d.panels
    view.innerHTML=tools('<input type=search id=gFind placeholder="Localizar ferramenta">'+(admin?btn('wingetRepair','Reparar WinGet'):btn('prefsGT','Ajustes GT')+btn('restoreGT','Restauração')+btn('optGT','Remover opcionais')))+
      '<div class="list gtPairs">'+items.map((v,i)=>btn('gi'+i,escapeText(v))).join('')+'</div>'
    if(admin)bind('wingetRepair',()=>action('wingetfix',null,'Registrar novamente o Instalador de Aplicativos para esta conta?',note))
    if(!admin){
      bind('prefsGT',()=>{show(3);gtPick=true})
      bind('restoreGT',()=>show(9));bind('optGT',()=>extra('optional'))
    }
    $('#gFind').oninput=e=>items.forEach((v,i)=>$('#gi'+i).hidden=!v.toLowerCase().includes(e.target.value.toLowerCase()))
    items.forEach((v,i)=>bind('gi'+i,()=>{
      const code=i===d.admin.length?'add_plan':i>d.admin.length?'del_plan':v
      if(!admin)return action('winpanel',v,null,note)
      const risk=v.includes('hibernação')?'Afeta energia, hibernação e inicialização rápida.':v.includes('menu de recuperação')?'Altera o menu de inicialização. Verifique se tem acesso à recuperação do PC.':v.includes('relógio')||v.includes('horário')?'Pode alterar o horário do sistema.':v.includes('Windows Update')?'Pausa temporariamente dois serviços e renomeia a pasta de downloads, sem excluir o conteúdo.':v.includes('Supremo')?'Pode aumentar consumo e temperatura.':'O Windows pode pedir elevação ou reinicialização.'
      action('maintenance',code,v+'?\n\n'+risk+' Esta ação não faz parte da restauração automática dos perfis.',note)
    }))
  }
  function auditView(){
    subtitle.textContent='Inspeção local. Consulte o estado atual antes de escolher uma ação no Windows.'
    const types={services:'Serviços',tasks:'Tarefas',updates:'Histórico de updates',pending:'Pendências'}
    view.innerHTML=tools(Object.entries(types).map(([k,v])=>btn('audit'+k,v)).join(''))+
      tools('<input type=search id=aq placeholder="Pesquisar resultado"><select id=asec><option>Todos</option><option>Segurança</option></select>'+btn('aopen','Windows Update'))+
      '<small id=acount>Consulte 275 serviços, 13 tarefas ou os dados locais do Windows Update.</small><div class=list id=alist></div>'
    let section='updates', entries=[]
    $('#asec').hidden=true
    bind('aopen',()=>action('winpanel',section==='services'?'Serviços':section==='tasks'?'Agendador de tarefas':'Windows Update',null,note))
    function draw(){
      const q=$('#aq').value.toLowerCase(),sec=$('#asec').selectedIndex===1
      const filtered=entries.filter(x=>(section!=='pending'||!sec||x.security)&&JSON.stringify(x).toLowerCase().includes(q))
      $('#acount').textContent=filtered.length+' resultados'+(section==='pending'?' • cache local, pode estar desatualizado':'')
      const results=['Não iniciada','Em andamento','Concluída','Parcial','Falhou','Cancelada']
      $('#alist').innerHTML=rows(filtered.map(x=>Array.isArray(x)?[x[0],x.slice(1).join(' · ')]:section==='updates'?[x.title,x.date+' · '+(results[x.result]||'—')]:[x.title,x.security?'Segurança • '+(x.severity||'—'):'Outros']))
    }
    $('#aq').oninput=draw;$('#asec').onchange=draw
    for(const [k,v] of Object.entries(types))bind('audit'+k,()=>action('wincheck',k,null,result=>{
      section=k;entries=result;$('#asec').hidden=k!=='pending';$('#aq').value='';$('#aopen').textContent=k==='tasks'?'Agendador de tarefas':k==='services'?'Serviços':'Windows Update';draw()
    }))
  }
  function mediaView(){
    subtitle.textContent='Trabalhe com uma mídia original do Windows x64. Não use pastas de trabalho com arquivos pessoais.'
    const labels={select:'Escolher ISO e calcular SHA-256',mount:'Montar somente leitura',extract:'Extrair mídia para pasta vazia',source:'Selecionar pasta pronta',drivers:'Adicionar drivers INF',create:'Gerar nova ISO com ADK',usb:'Copiar para USB vazio',unmount:'Desmontar ISO'}
    view.innerHTML='<div class="list gtPairs">'+Object.entries(labels).map(([k,t])=>btn('mi'+k,t)).join('')+'</div>'+
      tools(btn('getISO','Windows oficial')+btn('getADK','Ferramentas ADK')+btn('miinfo','Ver estado'))+'<small>Na extração, escolha primeiro a unidade montada e depois uma pasta vazia. Use somente drivers confiáveis. A cópia USB não formata a unidade nem garante inicialização. Os arquivos originais da instalação são preservados.</small>'
    bind('getISO',()=>action('winpanel','Windows 11 oficial',null,note))
    bind('getADK',()=>action('winpanel','Instalação do ADK',null,note))
    bind('miinfo',()=>action('media','info',null,x=>note('ADK • '+(x.adk?'disponível':'ausente')+'\nISO • '+(x.iso||'não selecionada')+'\nPasta • '+(x.root||'não selecionada'))))
    for(const [k,t] of Object.entries(labels))bind('mi'+k,()=>action('media',k,['select','source'].includes(k)?null:t+'? A operação pode levar vários minutos.',note))
  }
  function styleView(){
    subtitle.textContent='Aparência do SK Optimizer e créditos'
    view.innerHTML=tools('<select id=gTheme><option value=dark>Escuro</option><option value=light>Claro</option><option value=auto>Automático</option></select><input type=range id=gZoom min=85 max=125 step=5><span id=zoomText></span>'+btn('gStyle','Salvar',true)+btn('gReset','Padrão'))+'<small>Dados do catálogo adaptados do GTweaks / WinUtil • CT Tech Group LLC</small><div class=list><small>'+escapeText(d.license)+'</small></div>'
    $('#gTheme').value=d.prefs.theme||'dark';$('#gZoom').value=d.prefs.size||100
    function values(){return {theme:$('#gTheme').value,size:Number($('#gZoom').value)}}
    function preview(){appearance(values());$('#zoomText').textContent=values().size+'%'}
    $('#gTheme').onchange=preview;$('#gZoom').oninput=preview
    bind('gStyle',()=>{const v=values();action('appearance',v,null,n=>{d.prefs=v;note(n)})})
    bind('gReset',()=>{$('#gTheme').value='dark';$('#gZoom').value=100;preview()})
    preview()
  }
  open(gtTab)
}
let gtPick=false
