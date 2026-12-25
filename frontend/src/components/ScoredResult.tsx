import type { Attempt, Unit } from '../api'
import { band } from '../util'

function Score({ label, value }: { label: string; value: number }) {
  return (
    <div className={`score ${band(value)}`}>
      <span className="score-value">{Math.round(value)}</span>
      <span className="score-label">{label}</span>
    </div>
  )
}

function Syllables({ units, fallback }: { units: Unit[]; fallback: string }) {
  if (!units.length) return <>{fallback}</>
  return (
    <>
      {units.map((u, i) => (
        <span key={i} className={`syl ${band(u.score)}`} title={`${u.text}: ${Math.round(u.score)}`}>
          {u.text}
        </span>
      ))}
    </>
  )
}

/** Without Azure we only know which words were understood, so don't dress it up as pronunciation scores. */
function Understood({ attempt }: { attempt: Attempt }) {
  return (
    <div className="result">
      <div className="scores"><Score label="% understood" value={attempt.pron_score} /></div>
      <p className="scored-sentence" lang="ko">
        {attempt.words.map((w, i) => <span key={i} className={`word syl ${band(w.accuracy)}`}>{w.word}</span>)}
      </p>
      <p className="small muted">Heard: <span lang="ko">{attempt.recognized_text}</span></p>
      <div className="feedback">{attempt.feedback}</div>
    </div>
  )
}

export function ScoredResult({ attempt }: { attempt: Attempt }) {
  if (attempt.method === 'match') return <Understood attempt={attempt} />
  return (
    <div className="result">
      <div className="scores">
        <Score label="Overall" value={attempt.pron_score} />
        <Score label="Accuracy" value={attempt.accuracy} />
        <Score label="Fluency" value={attempt.fluency} />
        <Score label="Complete" value={attempt.completeness} />
      </div>
      <p className="scored-sentence" lang="ko">
        {attempt.words.map((w, i) => (
          <span
            key={i}
            className={`word ${w.error_type === 'Omission' ? 'omitted' : ''} ${w.error_type === 'Insertion' ? 'inserted' : ''}`}
            title={`${w.word}: ${Math.round(w.accuracy)}${w.error_type !== 'None' ? ` (${w.error_type})` : ''}`}
          >
            {w.error_type === 'Omission' ? w.word : <Syllables units={w.syllables} fallback={w.word} />}
          </span>
        ))}
      </p>
      <p className="small muted legend">
        <span className="syl good">●</span> ≥80 <span className="syl ok">●</span> 60–79 <span className="syl bad">●</span> &lt;60
        · <s>struck</s> = skipped word · heard: <span lang="ko">{attempt.recognized_text || '—'}</span>
      </p>
      {attempt.feedback && <div className="feedback">{attempt.feedback}</div>}
    </div>
  )
}
