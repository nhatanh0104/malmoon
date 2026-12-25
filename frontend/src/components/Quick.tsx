import { useEffect, useRef, useState } from 'react'
import { api, ttsUrl, type QuickPrompt, type QuickResult, type Spoken } from '../api'
import { message, play } from '../util'
import { AudioButton } from './AudioButton'
import { Finish } from './Finish'
import { MicButton } from './MicButton'
import { ShadowPanel } from './ShadowPanel'
import { TypeInstead } from './TypeInstead'

const LIMIT = 6

export function Quick({ again }: { again: () => void }) {
  const [prompts, setPrompts] = useState<QuickPrompt[] | null>(null)
  const [at, setAt] = useState(0)
  const [phase, setPhase] = useState<'listen' | 'answer' | 'speaking' | 'checking' | 'result'>('listen')
  const [result, setResult] = useState<QuickResult | null>(null)
  const [worked, setWorked] = useState(0)
  const [reaction, setReaction] = useState<number | null>(null)
  const [showText, setShowText] = useState(false)
  const [error, setError] = useState('')
  const heardAt = useRef(0)
  const alive = useRef(true)
  useEffect(() => {
    alive.current = true
    return () => {
      alive.current = false
    }
  }, [])

  async function ask(p: QuickPrompt, i: number) {
    setPhase('listen')
    setResult(null)
    setReaction(null)
    setShowText(false)
    setError('')
    try {
      await play(ttsUrl(p.ko, 100, i % 2 ? 'b' : 'a'))
    } catch (e) {
      setError(message(e))
      setShowText(true)
    }
    if (!alive.current) return
    heardAt.current = performance.now()
    // If they started talking over the prompt, leave that recording alone.
    setPhase((now) => (now === 'listen' ? 'answer' : now))
  }

  async function begin() {
    try {
      const got = await api.quick()
      setPrompts(got)
      void ask(got[0], 0)
    } catch (e) {
      setError(message(e))
    }
  }

  if (!prompts)
    return (
      <div>
        <p className="tip">Five people will talk to you. Don't build a perfect sentence: a short, natural answer beats a slow, long one.</p>
        <button className="btn big" onClick={begin}>Start</button>
        {error && <p className="error" role="alert">{error}</p>}
      </div>
    )
  if (at >= prompts.length)
    return <Finish title={`${worked} of ${prompts.length} replies landed`} again={again}><p>Replay the ones that were hard. Speed comes from having answers ready.</p></Finish>

  const p = prompts[at]

  async function send(input: Spoken) {
    setPhase('checking')
    setError('')
    try {
      const r = await api.quickAnswer(p, input)
      setResult(r)
      if (r.works) setWorked((w) => w + 1)
      setPhase('result')
    } catch (e) {
      setError(message(e))
      setPhase('speaking') // no second countdown after a technical failure
    }
  }

  function next() {
    const n = at + 1
    setAt(n)
    if (n < prompts!.length) void ask(prompts![n], n)
    else api.done('quick', Math.round((worked / prompts!.length) * 100)).catch((e) => setError(message(e)))
  }

  return (
    <div className="panel">
      <p className="muted small">{at + 1} of {prompts.length}</p>
      <div className="row">
        <h3>{p.who}</h3>
        <span className={`register ${p.casual ? 'casual' : 'polite'}`}>{p.casual ? 'Reply in 반말' : 'Reply in 존댓말'}</span>
      </div>
      <div className="row prompt">
        <AudioButton key={at} text={p.ko} voice={at % 2 ? 'b' : 'a'} />
        {showText || result ? <span><span className="ko" lang="ko">{p.ko}</span><br /><span className="muted small">{p.en}</span></span>
          : <button className="link" onClick={() => setShowText(true)}>Show the text</button>}
      </div>
      {phase === 'answer' && <div className="fuse" key={at} style={{ animationDuration: `${LIMIT}s` }} />}
      {phase === 'result' && result ? (
        <>
          <div className={`verdict ${result.works ? 'good' : 'ok'}`} role="status">
            <strong>{result.works ? 'That works.' : 'Almost.'}</strong> You said: <span lang="ko">{result.heard}</span>
            <p>{result.comment}</p>
            {reaction !== null && <p className="muted small">You started after {reaction.toFixed(1)} s{reaction > LIMIT ? `. Aim for under ${LIMIT}.` : '.'}</p>}
          </div>
          <h3>A native speaker might say</h3>
          <div className="row prompt"><AudioButton text={result.natural_ko} /><span><span className="ko" lang="ko">{result.natural_ko}</span><br /><span className="muted small">{result.natural_en}</span></span></div>
          <ShadowPanel reference={result.natural_ko} />
          <button className="btn" onClick={next}>Next</button>
        </>
      ) : (
        <>
          <MicButton
            onWav={(audio, heard) => send(heard ? { text: heard } : { audio })}
            onStart={() => {
              if (phase === 'answer') setReaction((performance.now() - heardAt.current) / 1000)
              setPhase('speaking')
            }}
            disabled={phase === 'checking'}
            maxSeconds={20}
            label={phase === 'checking' ? 'Checking…' : 'Answer'}
          />
          <TypeInstead key={at} onSend={(text) => send({ text })} disabled={phase === 'checking'} />
        </>
      )}
      {error && <p className="error" role="alert">{error}</p>}
    </div>
  )
}
