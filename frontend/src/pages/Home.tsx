import { useEffect, useState } from 'react'
import { api, type Home as HomeT, type StepKey } from '../api'
import { Icon } from '../components/Icon'
import { PhraseCard } from '../components/PhraseCard'
import type { Tab } from '../lines'
import { message } from '../util'

const STEPS: Record<StepKey, { tab: Tab; ko: string; en: string; why: string; unit: string }> = {
  listen: { tab: 'lesson', ko: '듣기', en: 'Listen first', why: "Hear today's conversation before you read it.", unit: 'conversation' },
  shadow: { tab: 'lesson', ko: '따라 하기', en: 'Shadow', why: 'Copy the rhythm and speed out loud.', unit: 'lines' },
  challenge: { tab: 'challenge', ko: '도전', en: 'Challenge', why: 'Reply fast, catch reduced sounds, or retell.', unit: 'challenge' },
  talk: { tab: 'talk', ko: '대화', en: 'Talk', why: 'Use it for real in a role-play or free chat.', unit: 'replies' },
  review: { tab: 'review', ko: '복습', en: 'Review', why: "Recall phrases just before you'd forget them.", unit: 'cards' },
}
const DAYS = ['월', '화', '수', '목', '금', '토', '일']

export function Home({ go }: { go: (t: Tab) => void }) {
  const [home, setHome] = useState<HomeT | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.home().then(setHome).catch((e) => setError(message(e)))
  }, [])

  if (!home) return error ? <p className="error">{error}</p> : <p className="muted">Loading…</p>
  const current = home.plan.find((s) => s.done < s.goal)?.key

  return (
    <>
      <section>
        <div className="route-head">
          <div>
            <h2>{current ? "Today's route" : "You've arrived. Great work today!"}</h2>
            <p className="muted">{current ? 'About 20 minutes, mostly listening and speaking.' : 'Anything more is a bonus ride.'}</p>
          </div>
          <div className="week">
            <span className="streak"><strong>{home.streak}</strong> day{home.streak === 1 ? '' : 's'} in a row</span>
            <ol>
              {home.week.map((d, i) => (
                <li key={d.day} className={`${d.active ? 'active' : ''} ${d.day === home.today ? 'today' : ''}`} aria-label={`${d.day}: ${d.active ? 'practised' : 'no practice'}`}>
                  <span lang="ko">{DAYS[i]}</span>
                </li>
              ))}
            </ol>
          </div>
        </div>

        <ol className="route">
          {home.plan.map((s) => {
            const step = STEPS[s.key]
            const done = s.done >= s.goal
            return (
              <li key={s.key} data-line={step.tab} className={done ? 'done' : s.key === current ? 'current' : ''}>
                <span className="station">{done && <Icon name="check" size={16} />}</span>
                <div className="grow">
                  <h3><span lang="ko">{step.ko}</span> {step.en}</h3>
                  <p className="muted small">{step.why}</p>
                </div>
                <span className="count">{s.goal === 0 ? 'None due' : `${s.done}/${s.goal} ${step.unit}`}</span>
                <button className={s.key === current ? 'btn' : 'btn ghost'} onClick={() => go(step.tab)} aria-label={`Open ${step.en}`}>
                  {done ? 'More' : s.key === current ? 'Start' : 'Open'}
                </button>
              </li>
            )
          })}
        </ol>
      </section>

      <section data-line="phrases">
        <div className="block-head">
          <h2>Five phrases for today</h2>
          <button className="link" onClick={() => go('phrases')}>All phrases</button>
        </div>
        <ul className="phrases">{home.phrases.map((p) => <PhraseCard key={p.ko} phrase={p} />)}</ul>
      </section>
    </>
  )
}
