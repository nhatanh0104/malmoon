import { useState } from 'react'
import { api, ttsUrl, type Lesson } from '../api'
import { message, play, voiceOf } from '../util'
import { ShadowPanel } from './ShadowPanel'

/** The app plays every other part; you say one speaker's lines from an English cue. */
export function RolePlay({ lesson }: { lesson: Lesson }) {
  const { lines } = lesson.body
  const speakers = [...new Set(lines.map((l) => l.speaker))]
  const [me, setMe] = useState('')
  const [at, setAt] = useState(0)
  const [peek, setPeek] = useState(false)
  const [scores, setScores] = useState<Record<number, number>>({})
  const [error, setError] = useState('')

  /** Play partner lines from `i` until it's my turn or the scene ends. */
  async function advance(i: number, role: string, soFar = scores) {
    setPeek(false)
    setError('')
    for (; i < lines.length && lines[i].speaker !== role; i++) {
      setAt(i)
      try {
        if (!(await play(ttsUrl(lines[i].ko, 100, voiceOf(lines, lines[i].speaker))))) return
      } catch (e) {
        setError(message(e))
      }
    }
    setAt(i)
    if (i >= lines.length) {
      const all = Object.values(soFar)
      api.done('roleplay', all.length ? Math.round(all.reduce((a, b) => a + b, 0) / all.length) : 0).catch(() => {})
    }
  }

  function begin(role: string) {
    setMe(role)
    setScores({})
    void advance(0, role, {})
  }

  if (!me)
    return (
      <div>
        <p className="tip">Close the script. You'll get an English cue for each of your lines, and the app plays everyone else.</p>
        <h3>Who do you want to be?</h3>
        <div className="row">
          {speakers.map((s) => <button key={s} className="btn big" lang="ko" onClick={() => begin(s)}>{s}</button>)}
        </div>
      </div>
    )

  const over = at >= lines.length
  const line = lines[at]
  const got = Object.values(scores)
  return (
    <div>
      <ol className="messages">
        {lines.slice(0, over ? at : at + 1).map((l, i) => {
          const mine = l.speaker === me
          const hidden = mine && i === at && !peek
          return (
            <li key={i} className={`msg ${mine ? 'user' : 'assistant'}`}>
              <span className="who" lang="ko">{l.speaker}</span>
              <div className="bubble">{hidden ? <em>{l.en}</em> : <span lang="ko">{l.ko}</span>}</div>
              {scores[i] !== undefined && <span className="small muted">Score {Math.round(scores[i])}</span>}
            </li>
          )
        })}
      </ol>
      {error && <p className="error" role="alert">{error}</p>}
      {over ? (
        <div className="finish">
          <h3>Scene complete</h3>
          <p>{got.length ? `Average score ${Math.round(got.reduce((a, b) => a + b, 0) / got.length)} over ${got.length} lines.` : 'Next time, try recording your lines.'}</p>
          <div className="row">
            <button className="btn" onClick={() => begin(me)}>Again, same part</button>
            <button className="btn ghost" onClick={() => setMe('')}>Switch parts</button>
          </div>
        </div>
      ) : line.speaker === me ? (
        <div className="turn">
          <p><strong>Your line.</strong> Say it in Korean. Different words are fine, but only the script gets scored.</p>
          <ShadowPanel key={at} reference={line.ko} lessonId={lesson.id} voice={voiceOf(lines, me)} onScored={(a) => { setScores((s) => ({ ...s, [at]: a.pron_score })); setPeek(true) }} />
          <div className="row">
            {!peek && <button className="btn ghost" onClick={() => setPeek(true)}>Show me the line</button>}
            <button className="btn" onClick={() => advance(at + 1, me)}>Continue</button>
          </div>
        </div>
      ) : (
        <p className="muted">Listen…</p>
      )}
    </div>
  )
}
