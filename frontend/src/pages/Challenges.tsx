import { useState } from 'react'
import { Dictation } from '../components/Dictation'
import { Quick } from '../components/Quick'
import { Retell } from '../components/Retell'
import { Icon } from '../components/Icon'
import { stopAudio } from '../util'

const GAMES = {
  quick: { ko: '바로 대답', en: 'Quick reply', time: '3 min', about: 'Someone says something to you. Start answering within 6 seconds, then hear what a native speaker would say.', trains: 'Trains thinking in Korean instead of translating.', View: Quick },
  dictation: { ko: '귀 트기', en: 'Catch the sound', time: '3 min', about: 'Real speech swallows syllables. Listen and fill in the shortened word.', trains: 'Trains your ear for fast, casual speech.', View: Dictation },
  retell: { ko: '더 빠르게', en: '60 · 45 · 30', time: '5 min', about: 'Talk about one topic three times, with less time each round and better phrases to borrow.', trains: 'Trains fluency: fewer pauses, longer runs.', View: Retell },
}

export function Challenges() {
  const [game, setGame] = useState<keyof typeof GAMES | null>(null)
  const [round, setRound] = useState(0)

  if (game) {
    const { View, ko, en } = GAMES[game]
    return (
      <section>
        <div className="block-head">
          <button className="btn ghost small" onClick={() => { stopAudio(); setGame(null) }}><Icon name="back" size={16} /> All challenges</button>
          <h2><span lang="ko">{ko}</span> {en}</h2>
        </div>
        <View key={round} again={() => setRound(round + 1)} />
      </section>
    )
  }
  return (
    <section className="games">
      {(Object.keys(GAMES) as (keyof typeof GAMES)[]).map((k) => {
        const g = GAMES[k]
        return (
          <button key={k} className="game" onClick={() => setGame(k)}>
            <span className="game-ko" lang="ko">{g.ko}</span>
            <span className="game-en">{g.en}<span className="muted"> · {g.time}</span></span>
            <span>{g.about}</span>
            <span className="muted small">{g.trains}</span>
          </button>
        )
      })}
    </section>
  )
}
