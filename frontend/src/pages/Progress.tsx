import { useEffect, useState } from 'react'
import { api, type Lesson, type Stats } from '../api'
import { ScoreChart } from '../components/ScoreChart'
import { band, message } from '../util'

const CHALLENGES = { quick: ['Quick reply', '%'], dictation: ['Catch the sound', '%'], retell: ['60 · 45 · 30', ' syllables/min'] }

export function Progress({ onDrill }: { onDrill: (l: Lesson) => void }) {
  const [stats, setStats] = useState<Stats | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api.stats().then(setStats).catch((e) => setError(message(e)))
  }, [])

  async function drill() {
    setBusy(true)
    setError('')
    try {
      onDrill(await api.drill())
    } catch (e) {
      setError(message(e))
    } finally {
      setBusy(false)
    }
  }

  if (!stats) return error ? <p className="error">{error}</p> : <p className="muted">Loading…</p>
  const azure = stats.score_kind === 'azure'
  const latest = stats.timeline.at(-1)
  return (
    <section className="progress">
      <div className="tiles">
        <div className="tile"><span className="tile-value">{stats.streak}</span><span className="tile-label">day streak</span></div>
        <div className="tile"><span className="tile-value">{latest ? Math.round(latest.pron) : '—'}</span><span className="tile-label">{azure ? 'latest avg score' : '% understood lately'}</span></div>
        <div className="tile"><span className="tile-value">{stats.total_attempts}</span><span className="tile-label">lines practiced</span></div>
        <div className="tile"><span className="tile-value">{stats.cards_total}</span><span className="tile-label">phrases collected</span></div>
      </div>

      <div className="block">
        <h3>Conversation</h3>
        <table className="table">
          <thead><tr><th>Practice</th><th>Finished</th><th>Best</th></tr></thead>
          <tbody>
            {stats.challenges.map((c) => (
              <tr key={c.kind}><td>{CHALLENGES[c.kind][0]}</td><td>{c.count}</td><td>{c.count ? `${Math.round(c.best)}${CHALLENGES[c.kind][1]}` : '—'}</td></tr>
            ))}
            <tr><td>Role-play missions</td><td>{stats.missions_done}</td><td>—</td></tr>
          </tbody>
        </table>
      </div>

      <div className="block">
        <h3>{azure ? 'Pronunciation score per day' : 'How much was understood per day'}</h3>
        {stats.timeline.length ? (
          <>
            <ScoreChart data={stats.timeline} kind={stats.score_kind} />
            <details>
              <summary className="small muted">Show as table</summary>
              <table className="table">
                <thead><tr><th>Day</th><th>Attempts</th><th>{azure ? 'Overall' : '% understood'}</th>{azure && <><th>Accuracy</th><th>Fluency</th></>}</tr></thead>
                <tbody>
                  {stats.timeline.map((d) => (
                    <tr key={d.day}><td>{d.day}</td><td>{d.attempts}</td><td>{d.pron}</td>{azure && <><td>{d.accuracy}</td><td>{d.fluency}</td></>}</tr>
                  ))}
                </tbody>
              </table>
            </details>
          </>
        ) : (
          <p className="muted">No attempts yet. Record a line in the Shadow step of a lesson.</p>
        )}
      </div>

      <div className="block">
        <div className="block-head">
          <h3>Sounds you miss most (last 30 days)</h3>
          <button className="btn small" onClick={drill} disabled={busy || !stats.weak_units.length}>
            {busy ? 'Building drill…' : 'Practice my weak sounds'}
          </button>
        </div>
        {error && <p className="error small">{error}</p>}
        {stats.weak_units.length ? (
          <table className="table">
            <thead><tr><th>Sound</th><th>Times</th><th>Avg score</th><th>In words</th></tr></thead>
            <tbody>
              {stats.weak_units.map((w) => (
                <tr key={`${w.kind}-${w.unit}`}>
                  <td lang="ko"><strong>{w.unit}</strong> <span className="muted small">{w.kind}</span></td>
                  <td>{w.count}</td>
                  <td><span className={`syl ${band(w.avg_score)}`}>{w.avg_score}</span></td>
                  <td lang="ko" className="small">{w.words.join(', ')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="muted">{azure ? 'Nothing logged yet.' : 'This list needs syllable scores, which come from the optional Azure key (see the README).'}</p>
        )}
      </div>
    </section>
  )
}
