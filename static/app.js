/* Estado da interface. A fonte persistente é o SQLite no servidor Python. */
let state, area='Meu dia';
const areas=['Meu dia','Faculdade','Estudos','Exercícios','Progresso','Lembretes e atividades'];
const $=s=>document.querySelector(s);
// Textos cadastrados nunca são inseridos como HTML sem escape (prevenção de XSS).
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const active=(t,d=state.today)=>t.recurrence==='daily'||t.day===d||(t.recurrence==='yearly'&&t.day.slice(5)===d.slice(5));
const done=(id,d=state.today)=>state.checks.some(c=>c.task_id===id&&c.day===d);
const minutes=t=>{const m=s=>Number(s.slice(0,2))*60+Number(s.slice(3));return Math.max(0,m(t.end)-m(t.start))};
function toast(text){$('#toast').textContent=text;$('#toast').style.display='block';clearTimeout(window.toastTimer);window.toastTimer=setTimeout(()=>$('#toast').style.display='none',4500)}
// Todas as alterações usam POST autenticado pela chave temporária da página.
async function api(path,data){const r=await fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json','X-Session':$('meta[name=session]').content},body:JSON.stringify(data)});const result=await r.json();if(!r.ok||result.ok===false)throw Error(result.error||'Não foi possível salvar.');return result}
async function load(){const r=await fetch('/api/state');if(!r.ok)throw Error('Servidor indisponível');state=await r.json();render()}
function taskCard(t,check=false){return `<article class="${check?'task':'card'} ${done(t.id)?'done':''}">${check?`<input type="checkbox" aria-label="Concluir ${esc(t.title)}" data-check="${t.id}" ${done(t.id)?'checked':''}>`:''}<div class="task-body"><p class="time">${esc(t.start)} — ${esc(t.end)}${t.recurrence==='daily'?' · Diário':` · ${esc(t.day)}${t.recurrence==='yearly'?' · Anual':''}`}</p><h3>${esc(t.title)}</h3><span class="badge">${esc(t.area)}</span>${done(t.id)?'<span class="badge">Concluído hoje</span>':''}${t.notes?`<p class="notes">${esc(t.notes)}</p>`:''}<div class="actions">${t.url?`<a href="${esc(t.url)}" target="_blank" rel="noopener noreferrer">${t.area==='Exercícios'?'Abrir vídeo de referência':'Abrir material'}</a>`:''}${t.google?'<span class="badge">Google Calendar · somente leitura</span>':`<button data-edit="${t.id}">Editar</button><button data-delete="${t.id}">Excluir</button>`}</div></div></article>`}
function render(){
 $('#nav').innerHTML=areas.map(a=>`<button data-area="${a}" class="${area===a?'active':''}">${a}</button>`).join('');
 $('#title').textContent=area;$('#date').textContent=new Date(state.today+'T12:00:00').toLocaleDateString('pt-BR',{weekday:'long',day:'numeric',month:'long'});
 $('#subtitle').textContent=({'Meu dia':'Um passo de cada vez. Organize o que importa hoje.','Faculdade':'Disciplinas, entregas e espaço para aprender.','Estudos':'Transforme cursos acumulados em pequenos avanços.','Exercícios':'Suas referências e seu registro de constância.','Progresso':'Veja o que você realizou, sem progresso inventado.','Lembretes e atividades':'Compromissos e datas que merecem atenção.'})[area];
 $('#mode').textContent=state.google_connected?'GOOGLE CALENDAR · Autorização local encontrada. Confira a última sincronização no Progresso. Notificações demo continuam simuladas.':state.demo?'MODO DEMONSTRAÇÃO · Exemplos fictícios. Agenda e notificações são serviços HTTP locais simulados.':'MODO INTEGRAÇÃO · Confira os serviços configurados e o histórico de execução.';
 const today=state.tasks.filter(t=>active(t)), completed=today.filter(t=>done(t.id));
 $('#stats').innerHTML=[['Atividades de hoje',today.length,'Planejadas na sua rotina'],['Concluídas',completed.length,'Marcadas por você'],['Seu ritmo',`${today.length?Math.round(completed.length/today.length*100):0}%`,'Conclusão das atividades de hoje']].map(([a,b,c])=>`<div class="stat"><span>${a}</span><strong>${b}</strong><span>${c}</span></div>`).join('');
 if(area==='Meu dia'){
  $('#content').innerHTML=`<div class="panel"><div class="section-head"><h2>Sua linha do tempo</h2><label>Almoço<select id="lunch"><option value="12" ${state.lunch==='12'?'selected':''}>12h às 13h</option><option value="13" ${state.lunch==='13'?'selected':''}>13h às 14h</option></select></label></div>${today.map(t=>taskCard(t,true)).join('')||'<p class="empty">Nenhuma atividade para hoje.</p>'}</div>`;
 }else if(area==='Progresso'){
  const rows=['Faculdade','Estudos','Exercícios'].map(a=>{const list=today.filter(t=>t.area===a),n=list.filter(t=>done(t.id)).length;return `<div class="progress-row"><h3>${a}</h3><span class="muted">${n} de ${list.length} atividades · ${list.filter(t=>done(t.id)).reduce((s,t)=>s+minutes(t),0)} min planejados concluídos</span><div class="bar"><div style="width:${list.length?n/list.length*100:0}%"></div></div></div>`}).join('');
  const bars=Array.from({length:7},(_,i)=>{const d=new Date(state.today+'T12:00:00');d.setDate(d.getDate()-6+i);const key=[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');const n=state.checks.filter(c=>c.day===key).length;return `<div class="day-bar"><span>${n}</span><i style="height:${Math.min(100,n*10)}px"></i>${d.toLocaleDateString('pt-BR',{weekday:'short'})}</div>`}).join('');
  $('#content').innerHTML=`<div class="cards"><div class="panel"><h2>Hoje por área</h2>${rows}<p class="help">Minutos são a duração planejada das tarefas marcadas, não um cronômetro.</p></div><div class="panel"><h2>Últimos 7 dias</h2><p>Quantidade de atividades concluídas.</p><div class="chart">${bars}</div></div></div><div class="panel" style="margin-top:20px"><div class="section-head"><h2>Central de automação</h2><button id="google-sync">Sincronizar Google Calendar</button><button class="primary" id="run">Demonstrar integrações</button></div><p class="help">O agendador roda a cada 60 segundos. O botão envia os itens pendentes de hoje, ignorando o horário para demonstrar o fluxo. No modo demo, as mensagens aparecem abaixo.</p>${state.logs.map(l=>`<div class="log ${l.status==='ERRO'?'error':''}"><strong>${esc(l.status)}</strong> · ${esc(l.created.replace('T',' '))}<br>${esc(l.message)}</div>`).join('')||'<p>Sem execuções registradas.</p>'}</div>`;
 }else{
  const list=state.tasks.filter(t=>t.area===area);$('#content').innerHTML=`${area==='Exercícios'?'<div class="notice">Cadastre exercícios e vídeos escolhidos por você. Os exemplos não constituem uma prescrição de treino.</div>':''}<div class="section-head"><h2>${list.length} atividade(s) cadastrada(s)</h2></div><div class="cards">${list.map(t=>taskCard(t)).join('')||'<p class="empty">Comece cadastrando sua primeira atividade.</p>'}</div>`;
 }
}
// Delegação de eventos: mantém os botões funcionando após redesenhar a tela.
document.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;try{
 if(b.dataset.area){area=b.dataset.area;render()}
 if(b.dataset.edit)openEditor(state.tasks.find(t=>t.id===Number(b.dataset.edit)));
 if(b.dataset.delete&&confirm('Excluir esta atividade e seu histórico de conclusão?')){await api('delete',{id:Number(b.dataset.delete)});await load();toast('Atividade excluída.')}
 if(b.id==='google-sync'){b.disabled=true;const r=await api('google-sync',{});await load();toast(`${r.count} compromisso(s) sincronizado(s) do Google.`)}
 if(b.id==='run'){b.disabled=true;const r=await api('run',{});await load();toast(`${r.count} lembrete(s) enviado(s).`)}
}catch(err){toast(err.message);b.disabled=false}});
document.addEventListener('change',async e=>{try{if(e.target.dataset.check){await api('check',{id:Number(e.target.dataset.check),done:e.target.checked});await load()}if(e.target.id==='lunch'){await api('lunch',{hour:e.target.value});await load();toast('Modelo de almoço atualizado.')}}catch(err){toast(err.message);await load()}});
function openEditor(task){const form=$('#task-form');form.reset();form.elements.id.value='';form.elements.day.value=state.today;if(task){for(const [k,v]of Object.entries(task))if(form.elements[k])form.elements[k].value=v}else if(areas.includes(area)&&!['Meu dia','Progresso'].includes(area))form.elements.area.value=area;$('#form-title').textContent=task?'Editar atividade':'Nova atividade';$('#editor').showModal()}
$('#new').onclick=()=>openEditor();$('#close').onclick=()=>$('#editor').close();
$('#task-form').onsubmit=async e=>{e.preventDefault();const data=Object.fromEntries(new FormData(e.target));try{await api('task',data);$('#editor').close();await load();toast('Atividade salva.')}catch(err){toast(err.message)}};
load().catch(err=>toast(err.message));
