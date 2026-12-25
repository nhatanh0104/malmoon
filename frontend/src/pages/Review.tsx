import { useCallback, useEffect, useState } from 'react'
import { api, ttsUrl, type Card } from '../api'
import { AudioButton } from '../components/AudioButton'
import { Icon } from '../components/Icon'
import { ShadowPanel } from '../components/ShadowPanel'
import { message, play, stopAudio } from '../util'

const GRADES = [
  { key: 'again', label: 'Again', hint: 'forgot' },
  { key: 'hard', label: 'Hard', hint: 'slow' },
  { key: 'good', label: 'Good', hint: 'got it' },
  { key: 'easy', label: 'Easy', hint: 'instant' },
]
type Mode = 'mix' | 'hear' | 'say'

/** New cards start as listening; once they stick, you have to produce them. */
const sideFor = (mode: Mode, card: Card) => (mode === 'mix' ? (card.reps < 2 ? 'hear' : 'say') : mode)

export function Review({ onChange }: { onChange: () => void }) {
  const [queue, setQueue] = useState<Card[] | null>(null)
  const [mode, setMode] = useState<Mode>('mix')
  const [flipped, setFlipped] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const card = queue?.[0]
  const side = card && sideFor(mode, card)

  useEffect(() => {
    api.dueCards().then(setQueue).catch((e) => setError(message(e)))
  }, [])

  // Listening cards play as soon as they come up.
  useEffect(() => {
    if (card && side === 'hear') play(ttsUrl(card.ko)).catch(() => {})
    return stopAudio
  }, [card, side])

  const flip = useCallback(() => {
    if (!card) return
    setFlipped(true)
    play(ttsUrl(card.ko)).catch(() => {})
  }, [card])

  const grade = useCallback(async (g: string) => {
    if (!queue?.length || busy) return
    const [now, ...rest] = queue
    setBusy(true)
    setError('')
    try {
      const updated = await api.review(now.id, g)
      // "Again" puts the card at the back of today's queue.
      setQueue(g === 'again' ? [...rest, updated] : rest)
      setFlipped(false)
      onChange()
    } catch (e) {
      setError(message(e))
    } finally {
      setBusy(false)
    }
  }, [queue, busy, onChange])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLElement && e.target.closest('button, input')) return
      if (!flipped && (e.key === ' ' || e.key === 'Enter')) {
        e.preventDefault()
        flip()
      } else if (flipped && '1234'.includes(e.key)) void grade(GRADES[Number(e.key) - 1].key)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [flipped, flip, grade])

  if (!queue) return error ? <p className="error">{error}</p> : <p className="muted">Loading…</p>
  if (!card)
    return (
      <section className="empty">
        <h2>Nothing due right now</h2>
        <p className="muted">Save phrases from the Phrases tab or a lesson, and they'll come back here on the right day.</p>
      </section>
    )

  return (
    <section className="review">
      <div className="review-bar">
        <span className="muted">{queue.length} to go</span>
        <div className="segmented" role="group" aria-label="Card type">
          {(['mix', 'hear', 'say'] as const).map((m) => (
            <button key={m} aria-pressed={mode === m} onClick={() => { setMode(m); setFlipped(false) }}>{{ mix: 'Mixed', hear: 'Hear it', say: 'Say it' }[m]}</button>
          ))}
        </div>
      </div>
      <div className="flashcard">
        {flipped ? (
          <>
            <p className="card-ko" lang="ko">{card.ko}</p>
            <p className="card-en">{card.en}</p>
            <AudioButton text={card.ko} />
            {card.example && <p className="example"><AudioButton text={card.example} /><span lang="ko">{card.example}</span></p>}
          </>
        ) : side === 'hear' ? (
          <>
            <button className="btn big" onClick={() => play(ttsUrl(card.ko)).catch((e) => setError(message(e)))}><Icon name="play" /> Hear it again</button>
            <p className="muted">What does it mean?</p>
          </>
        ) : (
          <>
            <p className="card-en">{card.en}</p>
            <p className="muted">Say it out loud in Korean.</p>
          </>
        )}
      </div>
      {flipped ? (
        <>
          <div className="grades">
            {GRADES.map((g) => (
              <button key={g.key} className={`grade ${g.key}`} disabled={busy} onClick={() => grade(g.key)}>{g.label}<small>{g.hint}</small></button>
            ))}
          </div>
          <ShadowPanel key={card.id} reference={card.ko} />
        </>
      ) : <button className="btn big" onClick={flip}>Show answer</button>}
      {error && <p className="error" role="alert">{error}</p>}
    </section>
  )
}
