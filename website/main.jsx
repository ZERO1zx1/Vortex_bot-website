import React, {createContext, useContext, useEffect, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {catalog} from './catalog.js'
import {commands, invite, guildId, installUrl, logo} from './app.js'

const Prefix = createContext('a!')

function DiscordLinks() {
  const [status, setStatus] = useState({text: 'Aether Discord'})
  useEffect(() => {
    let current
    async function refresh() {
      if (document.hidden) return
      current?.abort()
      const request = current = new AbortController()
      try {
        const response = await fetch('https://discord.com/api/v10/invites/' + invite + '?with_counts=true', {
          credentials: 'omit', referrerPolicy: 'no-referrer',
          signal: AbortSignal.any([request.signal, AbortSignal.timeout(8000)])
        })
        if (request.signal.aborted) return
        if (response.status === 404) {
          setStatus({disabled: true, text: 'Серверийн админаас шинэ урилга аваарай.'})
          return
        }
        if (!response.ok) throw Error()
        const data = await response.json()
        if (request.signal.aborted) return
        if (data.guild?.id !== guildId) {
          setStatus({disabled: true, text: 'Урилгыг баталгаажуулж чадсангүй.'})
          return
        }
        const total = data.approximate_member_count
        const online = data.approximate_presence_count
        if (![total, online].every(Number.isInteger)) throw Error()
        setStatus({text: total + ' гишүүн · ' + online + ' онлайн'})
      } catch {
        if (!request.signal.aborted) {
          setStatus(prev => ({...prev, text: 'Гишүүдийн тоо одоогоор харагдахгүй байна.'}))
        }
      }
    }
    refresh()
    const timer = setInterval(refresh, 120000)
    document.addEventListener('visibilitychange', refresh)
    return () => {
      current?.abort()
      clearInterval(timer)
      document.removeEventListener('visibilitychange', refresh)
    }
  }, [])
  return <>
    <div className="actions">
      <a className="btn" id="join" href={status.disabled ? undefined : 'https://discord.gg/' + invite}
         target="_blank" rel="noopener noreferrer">{status.disabled ? 'Урилга идэвхгүй' : 'Серверт элсэх'}</a>
      <a className="more" href={installUrl} target="_blank" rel="noopener noreferrer">Бот нэмэх ↗</a>
    </div>
    <div id="members" role="status" title="Discord-ын ойролцоо тоо">{status.text}</div>
  </>
}

function Landing() {
  return <>
    <header><nav>
      <a className="brand" href="#"><img alt="Aether" width="125" height="33" src={logo}/></a>
      <a href="#classes">Дүрүүд</a><a href="#world">Бүсүүд</a><a href="#commands">Командууд</a>
    </nav></header>
    <div className="hero">
      <div className="art" aria-hidden="true"/>
      <section>
        <small>DISCORD MMORPG</small>
        <h1>ШИНЭ SERVER.<br/><strong>ШИНЭ ЕРТӨНЦ.</strong></h1>
        <p>Discord дээр зургаан дүрээс нэгийг сонгож, Неон хотоос аяллаа эхлүүл. Найзуудтайгаа арван бүсийг судалж, боссуудтай тулалдаарай.</p>
        <DiscordLinks/>
      </section>
    </div>
  </>
}

function CopyButton({command}) {
  const value = useContext(Prefix) + command
  const [copied, setCopied] = useState(null)
  useEffect(() => {
    if (!copied) return
    const timer = setTimeout(() => setCopied(null), 1800)
    return () => clearTimeout(timer)
  }, [copied])
  async function copy() {
    try {
      await navigator.clipboard.writeText(value)
      setCopied(value)
    } catch {
      window.prompt('Командаа хуулна уу', value)
    }
  }
  return <button title="Команд хуулах" onClick={copy}>
    <code>{value}</code> {copied === value ? '✓ Хууллаа' : '⧉'}
  </button>
}

const stats = {strength:'Хүч', agility:'Хөдөлгөөн', intelligence:'Оюун ухаан', defense:'Хамгаалалт'}

function Classes() {
  const [hero, select] = useState(catalog.classes[0])
  return <section id="classes">
    <small>01 / CLASS SELECT</small><h2>Дүрээ сонго</h2>
    <div id="choices">{catalog.classes.map(item =>
      <button key={item.id} aria-pressed={hero === item} onClick={() => select(item)}>{item.name}</button>
    )}</div>
    <article id="detail" aria-live="polite">
      <div>
        <small>{hero.role}</small><h3>{hero.name}</h3><p>{hero.description}</p>
        <p>HP {hero.stats.max_hp} · Mana {hero.stats.max_mana}</p>
        <CopyButton command={'start ' + hero.id}/>
      </div>
      <div>{Object.entries(stats).map(([key,label]) =>
        <label key={key}>{label} · {hero.stats[key]}<meter max="10" value={hero.stats[key]}/></label>
      )}</div>
    </article>
    <p>Командаа хуулж, Aether ажилладаг Discord сувагт илгээнэ. Дүрийг нэг удаа үүсгэнэ.</p>
  </section>
}

function World() {
  return <section id="world">
    <small>02 / WORLD MAP</small><h2>Аяллын бүсүүд</h2>
    <div id="regions">{catalog.regions.map(region =>
      <details key={region.id}>
        <summary>Lv. {region.min_level} · {region.name}</summary>
        <p>{region.description}</p><CopyButton command={'travel ' + region.id}/>
      </details>
    )}</div>
  </section>
}

function Commands({input, setInput}) {
  const [query, setQuery] = useState('')
  const prefix = useContext(Prefix)
  const rows = Object.entries(commands).filter(([name,label]) =>
    (prefix + name + ' ' + label).toLowerCase().includes(query.trim().toLowerCase()))
  return <section id="commands">
    <small>03 / COMMANDS</small><h2>Командын лавлах</h2>
    <p>Серверийн админ угтварыг өөрчилсөн бол энд солиорой.</p>
    <div className="inputs">
      <label>Угтвар<input id="prefix" value={input} maxLength={16} onChange={e => setInput(e.target.value)}/></label>
      <label>Хайлт<input type="search" id="search" placeholder="Жишээ нь explore, аялал" value={query} onChange={e => setQuery(e.target.value)}/></label>
    </div>
    <div id="results">{rows.length ? rows.map(([name,label]) =>
      <div className="row" key={name}>{label}<CopyButton command={name}/></div>
    ) : 'Команд олдсонгүй.'}</div>
  </section>
}

function App() {
  const [input, setInput] = useState('a!')
  useEffect(() => {
    document.getElementById(location.hash.slice(1))?.scrollIntoView()
  }, [])
  return <>
    <Landing/>
    <main>
      <Prefix.Provider value={input.trim() || 'a!'}>
        <Classes/><World/><Commands input={input} setInput={setInput}/>
      </Prefix.Provider>
    </main>
    <footer>Aether &nbsp; / &nbsp; DISCORD MMORPG <a href="#">Дээш ↑</a></footer>
  </>
}

createRoot(document.getElementById('root')).render(<App/>)
