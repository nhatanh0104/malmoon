import { useEffect, useState } from 'react'
import { api, ttsUrl, type Lesson as LessonT, type Speed } from '../api'
import { AudioButton } from '../components/AudioButton'
import { Icon } from '../components/Icon'
import { RolePlay } from '../components/RolePlay'
import { ShadowPanel } from '../components/ShadowPanel'
import { message, play, preload, stopAudio, voiceOf } from '../util'

type Step = 'listen' | 'read' | 'shadow' | 'act'
const STEPS: { key: Step; ko: string; en: string }[] = [
  { key: 'listen', ko: '듣기', en: 'Listen' },
  { key: 'read', ko: '읽기', en: 'Understand' },
  { key: 'shadow', ko: '따라 하기', en: 'Shadow' },
  { key: 'act', ko: '역할극', en: 'Act it out' },
]

export function Lesson({ override, clearOverride }: { override: LessonT | null; clearOverride: () => void }) {
  const [fetched, setFetched] = useState<LessonT | null>(null)
  const [loading, setLoading] = useState(override ? '' : "Preparing today's lesson…")
  const [error, setError] = useState('')
  const lesson = override ?? fetched

  useEffect(() => {
    if (override) return
    let stale = false
    api.today()
      .then((l) => !stale && setFetched(l))
      .catch((e) => !stale && setError(message(e)))
      .finally(() => !stale && setLoading(''))
    return () => {
      stale = true
    }
    // Only the first render decides; later lessons come from the buttons below.
    // oxlint-disable-next-line react/exhaustive-deps
  }, [])

  async function fresh(kind: 'dialogue' | 'article') {
    stopAudio()
    setLoading(kind === 'article' ? 'Simplifying a real news article…' : 'Writing a new conversation…')
    setError('')
    try {
      setFetched(await api.newLesson(kind))
      clearOverride()
    } catch (e) {
      setError(message(e))
    } finally {
      setLoading('')
    }
  }

  return (
    <section>
      {loading && <p className="muted loading" role="status">{loading}</p>}
      {error && <p className="error" role="alert">{error}</p>}
      {lesson && !loading && <LessonView key={lesson.id} lesson={lesson} />}
      <div className="row more">
        <button className="btn ghost" onClick={() => fresh('dialogue')} disabled={!!loading}>New conversation</button>
        <button className="btn ghost" onClick={() => fresh('article')} disabled={!!loading}>Real news article</button>
      </div>
    </section>
  )
}

function LessonView({ lesson }: { lesson: LessonT }) {
  const [step, setStep] = useState<Step>('listen')
  const b = lesson.body
  const hasRoles = new Set(b.lines.map((l) => l.speaker).filter(Boolean)).size > 1
  const steps = STEPS.filter((s) => s.key !== 'act' || hasRoles)
  const next = steps[steps.findIndex((s) => s.key === step) + 1]

  function to(s: Step) {
    stopAudio()
    setStep(s)
  }

  return (
    <article>
      <h2 className="lesson-title" lang="ko">{b.title}</h2>
      {lesson.kind === 'drill'
        ? <><p>{b.title_en}</p><div className="feedback">{b.situation}</div></>
        : <p>{b.title_en}. <span className="muted">{b.situation}</span></p>}
      {b.source_url && <a className="small" href={b.source_url} target="_blank" rel="noreferrer">Read the original article</a>}

      <div className="steps">
        {steps.map((s, i) => (
          <button key={s.key} aria-current={s.key === step ? 'step' : undefined} onClick={() => to(s.key)}>
            <span className="step-no">{i + 1}</span><span><span lang="ko">{s.ko}</span> <span className="step-en">{s.en}</span></span>
          </button>
        ))}
      </div>

      {step === 'listen' && <Listen lesson={lesson} />}
      {step === 'read' && <Read lesson={lesson} />}
      {step === 'shadow' && <Shadow lesson={lesson} />}
      {step === 'act' && <RolePlay lesson={lesson} />}

      {next && <button className="btn next" onClick={() => to(next.key)}>Next: {next.en} <Icon name="next" size={18} /></button>}
    </article>
  )
}

function Listen({ lesson }: { lesson: LessonT }) {
  const { lines, questions = [] } = lesson.body
  const [rate, setRate] = useState<Speed>(100)
  const [now, setNow] = useState<number | null>(null)
  const [answers, setAnswers] = useState<Record<number, number>>({})
  const [logged, setLogged] = useState(false)
  const [error, setError] = useState('')

  const clip = (i: number) => ttsUrl(lines[i].ko, rate, voiceOf(lines, lines[i].speaker))

  async function run(from: number, to: number) {
    setError('')
    try {
      for (let i = from; i < to; i++) {
        setNow(i)
        if (i + 1 < to) preload(clip(i + 1)).catch(() => {}) // reported when its turn comes
        // Cut off: whoever interrupted now owns the highlight.
        if (!(await play(clip(i)))) return
      }
      setNow(null)
    } catch (e) {
      setNow(null)
      setError(message(e))
    }
  }

  function halt() {
    stopAudio()
    setNow(null)
  }

  function log(score: number) {
    setLogged(true)
    api.done('listen', score).catch((e) => setError(message(e)))
  }

  function answer(q: number, option: number) {
    const all = { ...answers, [q]: option }
    setAnswers(all)
    if (Object.keys(all).length === questions.length)
      log(Math.round((questions.filter((x, i) => x.answer === all[i]).length / questions.length) * 100))
  }

  return (
    <div>
      <p className="tip">Don't read yet. Listen once for the main idea, then again for details. Tap a bar to replay one line.</p>
      <div className="player">
        <button className="btn big" onClick={() => (now === null ? run(0, lines.length) : halt())}>
          <Icon name={now === null ? 'play' : 'stop'} /> {now === null ? 'Play it all' : 'Stop'}
        </button>
        <div className="segmented" role="group" aria-label="Speed">
          {([80, 100, 120] as const).map((r) => (
            <button key={r} aria-pressed={rate === r} onClick={() => setRate(r)}>{r / 100}×</button>
          ))}
        </div>
      </div>
      <ol className="bars">
        {lines.map((l, i) => (
          <li key={i} className={`${voiceOf(lines, l.speaker)} ${now === i ? 'now' : ''}`}>
            <button style={{ width: `${Math.min(100, 22 + l.ko.length * 1.8)}%` }} onClick={() => run(i, i + 1)} aria-label={`Replay line ${i + 1}`}>
              <span lang="ko">{l.speaker || i + 1}</span>
            </button>
          </li>
        ))}
      </ol>
      {error && <p className="error" role="alert">{error}</p>}
      {questions.map((q, qi) => (
        <fieldset key={qi} className="question">
          <legend>{q.q}</legend>
          {q.options.map((o, oi) => {
            const picked = answers[qi]
            const mark = picked === undefined ? '' : oi === q.answer ? 'right' : oi === picked ? 'wrong' : ''
            return <button key={oi} className={`option ${mark}`} disabled={picked !== undefined} onClick={() => answer(qi, oi)}>{o}</button>
          })}
        </fieldset>
      ))}
      {!questions.length && (
        <button className="btn ghost" disabled={logged} onClick={() => log(100)}>{logged ? 'Marked as listened' : "I've listened to it"}</button>
      )}
    </div>
  )
}

function Read({ lesson }: { lesson: LessonT }) {
  const b = lesson.body
  const [showEn, setShowEn] = useState(false)
  const [saved, setSaved] = useState('')

  async function saveVocab() {
    try {
      const r = await api.addCards(b.vocab, `lesson ${lesson.id}`)
      setSaved(`Added ${r.added} card${r.added === 1 ? '' : 's'}${r.skipped ? `, ${r.skipped} already saved` : ''}`)
    } catch (e) {
      setSaved(message(e))
    }
  }

  return (
    <div>
      <label className="toggle"><input type="checkbox" checked={showEn} onChange={(e) => setShowEn(e.target.checked)} /> Show English</label>
      <ol className="script">
        {b.lines.map((l, i) => (
          <li key={i} className={voiceOf(b.lines, l.speaker)}>
            {l.speaker && <span className="speaker" lang="ko">{l.speaker}</span>}
            <div className="grow"><p className="ko" lang="ko">{l.ko}</p>{showEn && <p className="muted small">{l.en}</p>}</div>
            <AudioButton text={l.ko} voice={voiceOf(b.lines, l.speaker)} />
          </li>
        ))}
      </ol>

      {!!b.spoken?.length && (
        <>
          <h3>What you heard</h3>
          <ul className="forms">
            {b.spoken.map((s) => (
              <li key={s.form}>
                <p><strong lang="ko">{s.form}</strong> <span className="muted">from <span lang="ko">{s.full}</span></span></p>
                <p className="small">{s.note}</p>
              </li>
            ))}
          </ul>
        </>
      )}

      {b.vocab.length > 0 && (
        <>
          <div className="block-head">
            <h3>Words and phrases</h3>
            <button className="btn ghost small" onClick={saveVocab}><Icon name="plus" size={16} /> Save all as cards</button>
            <span className="muted small" role="status">{saved}</span>
          </div>
          <ul className="vocab">
            {b.vocab.map((v, i) => (
              <li key={i}>
                <AudioButton text={v.ko} />
                <div><strong lang="ko">{v.ko}</strong> {v.en}<div className="small muted" lang="ko">{v.example}</div></div>
              </li>
            ))}
          </ul>
        </>
      )}

      {b.grammar.length > 0 && (
        <>
          <h3>Patterns</h3>
          {b.grammar.map((g, i) => (
            <div key={i} className="grammar">
              <strong lang="ko">{g.pattern}</strong>
              <p>{g.explanation}</p>
              <p className="example"><AudioButton text={g.example} /><span lang="ko">{g.example}</span></p>
            </div>
          ))}
        </>
      )}
    </div>
  )
}

function Shadow({ lesson }: { lesson: LessonT }) {
  const { lines } = lesson.body
  const [open, setOpen] = useState(0)
  return (
    <div>
      <p className="tip">Play a line and speak along with it, a beat behind. Then record yourself. Aim for the melody first, perfect sounds second.</p>
      <ol className="script">
        {lines.map((l, i) => {
          const voice = voiceOf(lines, l.speaker)
          return (
            <li key={i} className={`${voice} ${open === i ? 'open' : ''}`}>
              {l.speaker && <span className="speaker" lang="ko">{l.speaker}</span>}
              <div className="grow"><p className="ko" lang="ko">{l.ko}</p>{open === i && <p className="muted small">{l.en}</p>}</div>
              <AudioButton text={l.ko} voice={voice} />
              <AudioButton text={l.ko} voice={voice} slow />
              {open === i
                ? <div className="full"><ShadowPanel reference={l.ko} lessonId={lesson.id} voice={voice} /></div>
                : <button className="icon-btn" aria-label={`Practise line ${i + 1}`} onClick={() => setOpen(i)}><Icon name="mic" size={18} /></button>}
            </li>
          )
        })}
      </ol>
    </div>
  )
}
