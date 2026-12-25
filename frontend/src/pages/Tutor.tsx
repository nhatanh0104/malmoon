import { useEffect, useRef, useState } from 'react'
import { api, ttsUrl, type ChatMsg, type ChatSession, type Mission, type Spoken, type Suggestion } from '../api'
import { AudioButton } from '../components/AudioButton'
import { Icon } from '../components/Icon'
import { MicButton } from '../components/MicButton'
import { ShadowPanel } from '../components/ShadowPanel'
import { TypeInstead } from '../components/TypeInstead'
import { message, play, stopAudio } from '../util'

const LEVELS = ['', 'Easy', 'Medium', 'Hard']
type Open = { session: ChatSession; messages: ChatMsg[]; fresh: boolean }

export function Tutor() {
  const [chat, setChat] = useState<Open | null>(null)
  const [missions, setMissions] = useState<Mission[]>([])
  const [past, setPast] = useState<ChatSession[]>([])
  const [topic, setTopic] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (chat) return
    Promise.all([api.missions(), api.chats()])
      .then(([m, c]) => {
        setMissions(m)
        setPast(c)
      })
      .catch((e) => setError(message(e)))
  }, [chat])

  async function open(fn: () => Promise<{ session: ChatSession; messages: ChatMsg[] }>, fresh: boolean) {
    setBusy(true)
    setError('')
    try {
      setChat({ ...(await fn()), fresh })
      window.scrollTo(0, 0)
    } catch (e) {
      setError(message(e))
    } finally {
      setBusy(false)
    }
  }

  if (chat)
    return <Chat key={chat.session.id} start={chat} mission={missions.find((m) => m.id === chat.session.mission)} onLeave={() => { stopAudio(); setChat(null) }} />

  return (
    <section>
      {error && <p className="error" role="alert">{error}</p>}
      <h2>Role-play missions</h2>
      <p className="muted">Real situations with goals to reach. Stay in Korean and get through it.</p>
      <div className="games missions">
        {missions.map((m) => (
          <button key={m.id} className="game" disabled={busy} onClick={() => open(() => api.newChat({ mission: m.id }), true)}>
            <span className="game-ko" lang="ko">{m.title_ko}</span>
            <span className="game-en">{m.title}<span className="muted"> · {LEVELS[m.level]}</span></span>
            <span className="small">{m.scene}</span>
            {m.cleared && <span className="cleared"><Icon name="check" size={16} /> Cleared</span>}
          </button>
        ))}
      </div>

      <h2>Free talk</h2>
      <form className="row" onSubmit={(e) => { e.preventDefault(); void open(() => api.newChat({ topic }), true) }}>
        <input className="input" aria-label="Topic" placeholder="Any topic, or leave it empty" value={topic} onChange={(e) => setTopic(e.target.value)} />
        <button className="btn" disabled={busy}>Start talking</button>
      </form>

      {past.length > 0 && (
        <>
          <h2>Earlier conversations</h2>
          <ul className="past">
            {past.map((s) => (
              <li key={s.id}>
                <button className="link" onClick={() => open(() => api.chat(s.id), false)}>{s.topic || 'Free talk'}</button>{' '}
                <span className="muted small">{new Date(`${s.created_at.replace(/Z$/, '')}Z`).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })}</span>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  )
}

function Chat({ start, mission, onLeave }: { start: Open; mission?: Mission; onLeave: () => void }) {
  const [session, setSession] = useState(start.session)
  const [messages, setMessages] = useState(start.messages)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [listenFirst, setListenFirst] = useState(() => localStorage.getItem('listenFirst') !== 'off')
  const [shown, setShown] = useState<Set<number>>(new Set())
  const [ideas, setIdeas] = useState<Suggestion[]>([])
  const [retry, setRetry] = useState<number | null>(null)
  const bottom = useRef<HTMLDivElement>(null)
  const voice = mission?.voice ?? 'a'
  const goals = new Set(session.goals_done.split(',').filter(Boolean).map(Number))

  useEffect(() => {
    if (start.fresh) play(ttsUrl(start.messages[0].ko, 100, voice)).catch(() => {})
    return stopAudio
  }, [start, voice])
  useEffect(() => {
    if (ideas.length || messages.length > start.messages.length) bottom.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages, ideas, start])

  async function run(fn: () => Promise<void>) {
    setBusy(true)
    setError('')
    try {
      await fn()
    } catch (e) {
      setError(message(e))
    } finally {
      setBusy(false)
    }
  }

  const send = (input: Spoken) =>
    run(async () => {
      const r = await api.turn(session.id, input)
      setSession(r.session)
      setMessages((m) => [...m, r.user, r.assistant])
      setIdeas([])
      play(ttsUrl(r.assistant.ko, 100, voice)).catch((e) => setError(message(e)))
    })

  return (
    <section className="chat">
      <div className="block-head">
        <button className="btn ghost small" onClick={onLeave}><Icon name="back" size={16} /> Leave</button>
        <h2>{session.topic || 'Free talk'}</h2>
        <label className="toggle">
          <input
            type="checkbox"
            checked={listenFirst}
            onChange={(e) => {
              setListenFirst(e.target.checked)
              localStorage.setItem('listenFirst', e.target.checked ? 'on' : 'off')
            }}
          /> Listen before reading
        </label>
      </div>

      {mission && (
        <div className="panel goals">
          <p>{mission.scene}</p>
          <ul>
            {mission.goals.map((g, i) => (
              <li key={g} className={goals.has(i) ? 'done' : ''}><span className="tick">{goals.has(i) && <Icon name="check" size={14} />}</span>{g}</li>
            ))}
          </ul>
          {goals.size === mission.goals.length && <p className="verdict good" role="status"><strong>Mission cleared!</strong> Keep chatting, or leave and pick another.</p>}
          <details>
            <summary>Useful phrases</summary>
            <ul className="borrow">{mission.phrases.map((p) => <li key={p}><AudioButton text={p} /><span lang="ko">{p}</span></li>)}</ul>
          </details>
        </div>
      )}

      <ol className="messages" aria-live="polite">
        {messages.map((m) => {
          const hidden = m.role === 'assistant' && listenFirst && !shown.has(m.id)
          return (
            <li key={m.id} className={`msg ${m.role}`}>
              <div className="bubble">
                {m.role === 'assistant' && <AudioButton text={m.ko} voice={voice} />}
                {hidden ? <button className="link" onClick={() => setShown(new Set(shown).add(m.id))}>Show text</button> : (
                  <span><span lang="ko">{m.ko}</span>{m.role === 'assistant' && m.en && <><br /><span className="muted small">{m.en}</span></>}</span>
                )}
              </div>
              {m.correction && (
                <div className="correction">
                  <p>{m.correction}</p>
                  {m.corrected_ko && (retry === m.id
                    ? <><p className="ko" lang="ko">{m.corrected_ko}</p><ShadowPanel reference={m.corrected_ko} /></>
                    : <button className="btn ghost small" onClick={() => setRetry(m.id)}><Icon name="again" size={16} /> Say it the better way</button>)}
                </div>
              )}
            </li>
          )
        })}
      </ol>

      {ideas.length > 0 && (
        <div className="panel">
          <p className="muted small">Say one of these, or change it to fit you.</p>
          <ul className="borrow">{ideas.map((s) => <li key={s.ko}><AudioButton text={s.ko} /><span><span lang="ko">{s.ko}</span><br /><span className="muted small">{s.en}</span></span></li>)}</ul>
        </div>
      )}
      {error && <p className="error" role="alert">{error}</p>}
      <div className="chat-end" ref={bottom} />
      <div className="composer">
        <MicButton onWav={(audio, heard) => send(heard ? { text: heard } : { audio })} disabled={busy} label={busy ? 'Thinking…' : 'Speak'} />
        <TypeInstead onSend={(text) => send({ text })} disabled={busy} />
        <button className="btn ghost" disabled={busy} onClick={() => run(async () => setIdeas(await api.suggest(session.id)))}>I'm stuck</button>
      </div>
    </section>
  )
}
