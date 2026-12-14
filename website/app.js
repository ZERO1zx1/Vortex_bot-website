const get = selector => document.querySelector(selector)
const prefix = () => get('#prefix').value.trim() || 'a!'
let timeout
function copyButton(command) {
  const button = document.createElement('button')
  button.dataset.command = command
  const code = document.createElement('code')
  code.textContent = prefix() + command
  button.append(code,'  ⧉')
  button.title = 'Команд хуулах'
  button.onclick = async () => {
    try {
      await navigator.clipboard.writeText(code.textContent)
      const toast = get('output')
      toast.textContent = 'Командыг хууллаа'
      toast.hidden = false
      clearTimeout(timeout)
      timeout = setTimeout(()=>toast.hidden=true,1800)
    } catch {
      window.prompt('Командаа хуулна уу',code.textContent)
    }
  }
  return button
}
function select(index) {
  const c = catalog.classes[index]
  get('#choices').querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',i===index))
  const stats = [['strength','Хүч'],['agility','Хөдөлгөөн'],['intelligence','Оюун ухаан'],['defense','Хамгаалалт']]
  get('#detail').innerHTML = `<div><small>${c.role}</small><h3>${c.name}</h3>
    <p>${c.description}</p><p>HP ${c.stats.max_hp} · Mana ${c.stats.max_mana}</p></div>
    <div>${stats.map(([id,label])=>`<label>${label} · ${c.stats[id]}<meter max="10" value="${c.stats[id]}"></meter></label>`).join('')}</div>`
  get('#detail div').append(copyButton('start '+c.id))
}
catalog.classes.forEach((c,i)=>{
  const b=document.createElement('button')
  b.textContent=c.name
  b.onclick=()=>select(i)
  get('#choices').append(b)
})
select(0)
catalog.regions.forEach(r=>{
  const entry=document.createElement('details')
  entry.innerHTML=`<summary>Lv. ${r.min_level} · ${r.name}</summary><p>${r.description}</p>`
  entry.append(copyButton('travel '+r.id))
  get('#regions').append(entry)
})
const commands = {
  help:'Тусламжийн цэс', classes:'Дүрийн төрлүүд', profile:'Миний дүр',
  world:'Аялал ба бүсүүд', explore:'Орчноо судлах', discover:'Нээсэн бүсүүд',
  npc:'Нутгийн хүнтэй ярилцах', story:'Нээсэн түүхүүд', materials:'Олсон материал',
  enemies:'Илрүүлсэн дайснууд', adventure:'Адал явдал', boss:'Боссууд',
  skills:'Ур чадвар', inventory:'Эд зүйлс', balance:'Дансны үлдэгдэл',
  daily:'Өдрийн шагнал', rank:'Түвшин ба туршлага', cooldowns:'Хүлээх хугацаа'
}
function searchCommands() {
  const query=get('#search').value.trim().toLowerCase()
  const results=get('#results')
  results.replaceChildren()
  for(const [id,label] of Object.entries(commands)){
    if(!(prefix()+id+' '+label).toLowerCase().includes(query)) continue
    const row=document.createElement('div')
    row.className='row'
    row.append(label,copyButton(id))
    results.append(row)
  }
  if(!results.childElementCount) results.textContent='Команд олдсонгүй.'
}
get('#prefix').oninput=()=>{
  document.querySelectorAll('[data-command]').forEach(b=>b.firstChild.textContent=prefix()+b.dataset.command)
  searchCommands()
}
get('#search').oninput=searchCommands
searchCommands()
