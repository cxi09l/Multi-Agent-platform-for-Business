const $ = s => document.querySelector(s)
function add(parent, tag, text) {
  const el = document.createElement(tag)
  el.textContent = text
  parent.append(el)
  return el
}
for(let i=0;i<12;i++){
  const petal=document.createElementNS('http://www.w3.org/2000/svg','ellipse')
  for(const [k,v] of Object.entries({cx:0,cy:-16,rx:9,ry:20,transform:'rotate('+30*i+')'})) petal.setAttribute(k,v)
  $('#flower').append(petal)
}
const task = $('#prompt'), mode = $('#mode'), statusBox = $('#status')
const localTask = task.value
let state, csv, departments, team, source, example
async function api(path, data) {
  const r = await fetch(path, data ? {method:'POST', headers:{'Content-Type':'application/json'},body:JSON.stringify(data)} : {})
  const value = await r.json()
  if(!r.ok) throw Error(value.error || 'Запрос отклонён')
  return value
}
function error(e){ statusBox.textContent=e.message }
function render(){
  const local=mode.value==='local'
  task.readOnly=local
  task.placeholder='Опишите задачу для выбранных отделов…'
  $('#hint').textContent=local?'Фиксированный сценарий без ИИ. Загрузите CSV или запустите пример стрелкой.':
    state.model ? 'Модель '+state.model+' · '+state.host+' · Перед отправкой потребуется подтверждение.' :
    'Для свободных запросов задайте AI_ENDPOINT и AI_MODEL на сервере и перезапустите его. См. README.'
  $('#source').textContent=source
  $('#reset').hidden=csv===example
  $('#team').replaceChildren()
  team.forEach(d=>add($('#team'),'span',d))
  $('#agents').textContent='Отделы · '+team.length
  $('#go').disabled=!local&&!state.model
}
async function load(text,name){
  const names=await api('/inspect',{csv:text})
  csv=text
  source=name
  departments=names
  team=names.slice()
  statusBox.textContent=''
  render()
}
function modal(title,button,action){
  const body=$('#body')
  body.replaceChildren()
  $('dialog h2').textContent=title
  $('#confirm').textContent=button
  $('#confirm').onclick=()=>{if(action()!==false) $('dialog').close()}
  $('dialog').showModal()
  return body
}
$('#cancel').onclick=()=>$('dialog').close()
$('#agents').onclick=()=>{
  const body=modal('Отделы для задачи','Применить',()=>{
    const chosen=Array.from(body.querySelectorAll('input:checked'),x=>x.value)
    if(!chosen.length) return false
    team=chosen
    render()
  })
  for(const d of departments){
    const label=add(body,'label','')
    const box=add(label,'input','')
    box.type='checkbox'
    box.checked=team.includes(d)
    box.value=d
    label.append(' '+d)
  }
  add(body,'p','Выберите хотя бы один отдел. Названия берутся из CSV.')
}
$('#attach').onclick=()=>$('#file').click()
$('#file').onchange=async e=>{
  const file=e.target.files[0]
  if(!file) return
  try{
    if(file.size>48000) throw Error('Размер CSV ограничен 48 КБ.')
    await load(await file.text(),file.name)
  }catch(err){error(err)}
  e.target.value=''
}
$('#reset').onclick=()=>load(example,'Пример · example.csv').catch(error)
mode.onchange=()=>{
  task.value=mode.value==='local'?localTask:''
  statusBox.textContent=''
  render()
  task.focus()
}
function show(item){
  $('aside').classList.remove('open')
  const a=$('article')
  a.replaceChildren()
  a.hidden=false
  $('#intro').hidden=true
  add(a,'small',item.mode==='local'?'РАСЧЁТ ПО CSV':'ОТВЕТ МОДЕЛИ')
  add(a,'h2',item.prompt)
  add(a,'pre',item.summary)
  for(const report of item.reports){
    const entry=add(a,'details','')
    add(entry,'summary',report.name)
    add(entry,'pre',report.result)
  }
  window.scrollTo(0,0)
}
function historyList(){
  const nav=$('nav')
  nav.replaceChildren()
  if(!state.history.length) add(nav,'p','Здесь появятся отчёты')
  state.history.forEach((v,i)=>{
    const b=add(nav,'button',(state.history.length-i)+' · '+v.prompt)
    b.title=v.prompt
    b.onclick=()=>show(v)
  })
}
async function execute(data){
  document.querySelectorAll('form button, select, textarea').forEach(el=>el.disabled=true)
  statusBox.textContent='Работают отделы: '+data.team.join(', ')+'…'
  try{
    state.history=await api('/run',data)
    historyList()
    show(state.history[0])
    statusBox.textContent='Отчёт сохранён локально.'
  }catch(e){error(e)}
  finally{
    document.querySelectorAll('form button, select, textarea').forEach(el=>el.disabled=false)
    render()
  }
}
$('form').onsubmit=e=>{
  e.preventDefault()
  const data={prompt:task.value,mode:mode.value,team,csv}
  if(mode.value==='local') return execute(data)
  const body=modal('Передать данные модели?','Подтвердить',()=>execute({...data,approved:true}))
  add(body,'p',state.host+' · '+state.model+' · до '+(team.length+1)+' платных запросов. Каждый отдел получит задачу и собственные показатели. Координатор получит задачу и ответы отделов.')
  add(body,'pre',task.value)
  add(body,'p',source+' · '+team.join(', '))
  const check=add(body,'input','')
  check.type='checkbox'
  check.checked=true
  check.onchange=()=>{data.csv=check.checked?csv:''}
  body.append(' Передать показатели выбранных отделов')
}
$('#new').onclick=()=>{
  $('aside').classList.remove('open')
  $('article').hidden=true
  $('#intro').hidden=false
  statusBox.textContent=''
  if(mode.value==='ai') task.value=''
  task.focus()
}
$('#menu').onclick=()=>$('aside').classList.toggle('open')
$('main').addEventListener('click',e=>{if(e.target!==$('#menu')) $('aside').classList.remove('open')})
$('#theme').onclick=()=>document.body.classList.toggle('dark')
async function init(){
  $('#go').disabled=true
  state=await api('/state')
  example=await (await fetch('/example.csv')).text()
  await load(example,'Пример · example.csv')
  historyList()
}
init().catch(error)
