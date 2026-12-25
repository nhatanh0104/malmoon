import { useState } from 'react'
import { api, ttsUrl, type DictationItem, type Speed } from '../api'
import { message, normalize, play } from '../util'
import { Finish } from './Finish'
import { Icon } from './Icon'

type Verdict = 'right' | 'full' | 'wrong'

export function Dictation({ again }: { again: () => void }) {
  const [items, setItems] = useState<DictationItem[] | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [at, setAt] = useState(0)
  const [answer, setAnswer] = useState('')
  const [verdict, setVerdict] = useState<Verdict | null>(null)
  const [right, setRight] = useState(0)

  // Alternate voices so you don't learn just one speaker.
  const listen = (item: DictationItem, i: number, speed: Speed = 100) =>
    play(ttsUrl(item.ko, speed, i % 2 ? 'b' : 'a')).catch((e) => setError(message(e)))

  async function begin() {
    setLoading(true)
    setError('')
    try {
      const got = await api.dictation()
      setItems(got)
      void listen(got[0], 0)
    } catch (e) {
      setError(message(e))
    } finally {
      setLoading(false)
    }
  }

  if (!items)
    return (
      <div>
        <p className="tip">Turn your sound on. You'll hear each sentence at natural speed. Type exactly what you hear, not the dictionary form.</p>
        <button className="btn big" onClick={begin} disabled={loading}>{loading ? 'Writing sentences…' : 'Start'}</button>
        {error && <p className="error" role="alert">{error}</p>}
      </div>
    )

  if (at >= items.length)
    return (
      <Finish title={`${right} of ${items.length} caught`} again={again}>
        <ul className="forms">{items.map((i) => <li key={i.blank}><p><strong lang="ko">{i.blank}</strong> <span className="muted">from <span lang="ko">{i.full}</span></span></p><p className="small">{i.note}</p></li>)}</ul>
      </Finish>
    )

  const item = items[at]
  const [before, after] = item.ko.split(item.blank)

  function check() {
    const a = normalize(answer)
    const v: Verdict = a === normalize(item.blank) ? 'right' : a === normalize(item.full) ? 'full' : 'wrong'
    setVerdict(v)
    if (v === 'right') setRight(right + 1)
    void listen(item, at)
  }

  function next() {
    const n = at + 1
    setAt(n)
    setAnswer('')
    setVerdict(null)
    if (n < items!.length) void listen(items![n], n)
    else api.done('dictation', Math.round((right / items!.length) * 100)).catch((e) => setError(message(e)))
  }

  return (
    <form className="panel" onSubmit={(e) => { e.preventDefault(); if (verdict) next(); else if (answer.trim()) check() }}>
      <p className="muted small">{at + 1} of {items.length}</p>
      <div className="row">
        <button type="button" className="btn big" onClick={() => listen(item, at)}><Icon name="play" /> Listen</button>
        <button type="button" className="btn ghost" onClick={() => listen(item, at, 75)}>Slower</button>
      </div>
      <p className="cloze" lang="ko">
        {before}
        {verdict ? <mark>{item.blank}</mark> : (
          <input autoFocus key={at} className="input" aria-label="What did you hear?" autoComplete="off" value={answer} style={{ width: `${item.blank.length + 2.5}em` }} onChange={(e) => setAnswer(e.target.value)} />
        )}
        {after}
      </p>
      {verdict && (
        <div className={`verdict ${verdict === 'right' ? 'good' : verdict === 'full' ? 'ok' : 'bad'}`} role="status">
          <strong>{verdict === 'right' ? 'You caught it.' : verdict === 'full' ? "Right word, but that's the written form." : <>You typed <span lang="ko">{answer}</span>.</>}</strong>
          <p><span lang="ko">{item.full}</span> becomes <span lang="ko">{item.blank}</span>. {item.note}</p>
          <p className="muted">{item.en}</p>
        </div>
      )}
      {error && <p className="error" role="alert">{error}</p>}
      <div className="row">
        <button className="btn" disabled={!verdict && !answer.trim()}>{verdict ? 'Next' : 'Check'}</button>
        {!verdict && <button type="button" className="link" onClick={() => { setAnswer('—'); setVerdict('wrong') }}>I can't catch it</button>}
      </div>
    </form>
  )
}
