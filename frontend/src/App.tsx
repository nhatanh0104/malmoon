import { useCallback, useEffect, useState } from 'react'
import { api, type Lesson as LessonT } from './api'
import { Icon } from './components/Icon'
import { STATIONS, type Tab } from './lines'
import { Challenges } from './pages/Challenges'
import { Home } from './pages/Home'
import { Lesson } from './pages/Lesson'
import { Phrases } from './pages/Phrases'
import { Progress } from './pages/Progress'
import { Review } from './pages/Review'
import { Tutor } from './pages/Tutor'
import { stopAudio } from './util'

export default function App() {
  const [tab, setTab] = useState<Tab>('home')
  const [drill, setDrill] = useState<LessonT | null>(null)
  const [due, setDue] = useState(0)

  const refreshDue = useCallback(() => {
    api.dueCount().then(setDue).catch(() => {})
  }, [])
  useEffect(refreshDue, [tab, refreshDue])

  function go(t: Tab) {
    stopAudio()
    setTab(t)
    window.scrollTo(0, 0)
  }

  const at = STATIONS.findIndex((s) => s.key === tab)
  const here = STATIONS[at]
  const prev = STATIONS[at - 1]
  const next = STATIONS[at + 1]

  return (
    <div className="app" data-line={tab}>
      <nav className="linemap" aria-label="Main">
        {STATIONS.map((s) => (
          <button key={s.key} data-line={s.key} className="stop" aria-current={tab === s.key ? 'page' : undefined} onClick={() => go(s.key)}>
            <span className="dot">{s.key === 'review' && due > 0 && <span className="badge">{due > 99 ? '99+' : due}</span>}</span>
            <span className="stop-ko" lang="ko">{s.ko}</span>
            <span className="stop-en">{s.en}</span>
          </button>
        ))}
      </nav>

      <header className="sign">
        {prev ? (
          <button className="sign-side" onClick={() => go(prev.key)} aria-label={`Go to ${prev.en}`}><Icon name="back" /><span lang="ko">{prev.ko}</span></button>
        ) : <span className="sign-side" />}
        <h1 className="plate"><span lang="ko">{here.ko}</span><small>{here.en}</small></h1>
        {next ? (
          <button className="sign-side" onClick={() => go(next.key)} aria-label={`Go to ${next.en}`}><span lang="ko">{next.ko}</span><Icon name="next" /></button>
        ) : <span className="sign-side" />}
      </header>

      <main>
        {tab === 'home' && <Home go={go} />}
        {tab === 'lesson' && <Lesson override={drill} clearOverride={() => setDrill(null)} />}
        {tab === 'talk' && <Tutor />}
        {tab === 'challenge' && <Challenges />}
        {tab === 'phrases' && <Phrases />}
        {tab === 'review' && <Review onChange={refreshDue} />}
        {tab === 'progress' && (
          <Progress
            onDrill={(l) => {
              setDrill(l)
              go('lesson')
            }}
          />
        )}
      </main>
    </div>
  )
}
