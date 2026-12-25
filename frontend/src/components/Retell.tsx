import { useState } from 'react'
import { api, type RetellResult } from '../api'
import { message } from '../util'
import { AudioButton } from './AudioButton'
import { Finish } from './Finish'
import { MicButton } from './MicButton'

const TOPICS = [
  ['어제 한 일', 'What you did yesterday'],
  ['요즘 빠진 것', "Something you're into lately"],
  ['제일 좋아하는 음식', 'Your favourite food'],
  ['주말 계획', 'Your weekend plans'],
  ['친한 친구', 'A close friend'],
  ['최근에 본 영화나 드라마', 'A film or drama you saw recently'],
  ['기억에 남는 여행', 'A trip you remember'],
  ['한국어를 배우는 이유', "Why you're learning Korean"],
]
const LIMITS = [60, 45, 30]

export function Retell({ again }: { again: () => void }) {
  const [topic, setTopic] = useState('')
  const [rounds, setRounds] = useState<RetellResult[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (!topic)
    return (
      <div>
        <p className="tip">Pick a topic. You'll tell the same story three times: 60, 45, then 30 seconds. Keep going even when you make mistakes.</p>
        <div className="topics">
          {TOPICS.map(([ko, en]) => <button key={ko} className="game" onClick={() => setTopic(ko)}><strong lang="ko">{ko}</strong><span className="muted">{en}</span></button>)}
        </div>
      </div>
    )

  const n = rounds.length
  const feedback = rounds[0]?.feedback
  const top = Math.max(1, ...rounds.map((r) => r.rate))

  async function submit(audio: Blob, heard?: string) {
    setBusy(true)
    setError('')
    try {
      const all = [...rounds, await api.retell(topic, n + 1, audio, heard)]
      setRounds(all)
      if (all.length === 3) await api.done('retell', all[2].rate)
    } catch (e) {
      setError(message(e))
    } finally {
      setBusy(false)
    }
  }

  const speeds = n > 0 && (
    <dl className="speeds">
      {rounds.map((r, i) => (
        <div key={i}><dt>{LIMITS[i]} s</dt><dd><span className="speed-bar" style={{ width: `${(r.rate / top) * 70}%` }} />{r.rate} <span className="muted small">syllables/min</span></dd></div>
      ))}
    </dl>
  )

  if (n === 3) {
    const gain = rounds[2].rate - rounds[0].rate
    return (
      <Finish title={gain > 0 ? `${gain} syllables a minute faster` : 'Three rounds done'} again={again}>
        {speeds}
        <p>Last round: <span lang="ko">{rounds[2].heard}</span></p>
      </Finish>
    )
  }

  return (
    <div className="panel">
      <p className="muted small">Round {n + 1} of 3</p>
      <h3 className="ko" lang="ko">{topic}</h3>
      {speeds}
      {feedback && (
        <>
          <p>{feedback.comment}</p>
          <h3>Borrow these this round</h3>
          <ul className="borrow">{feedback.chunks.map((c) => <li key={c.ko}><AudioButton text={c.ko} /><span><strong lang="ko">{c.ko}</strong> <span className="muted">{c.en}</span></span></li>)}</ul>
          <details>
            <summary>Your story in natural Korean</summary>
            <p className="example"><AudioButton text={feedback.better_ko} /><span><span lang="ko">{feedback.better_ko}</span><br /><span className="muted small">{feedback.better_en}</span></span></p>
          </details>
        </>
      )}
      <MicButton key={n} onWav={submit} disabled={busy} maxSeconds={LIMITS[n]} countdown label={busy ? 'Listening back…' : `Start ${LIMITS[n]} seconds`} />
      {error && <p className="error" role="alert">{error}</p>}
    </div>
  )
}
