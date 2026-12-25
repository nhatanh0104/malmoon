import { useEffect, useState } from 'react'
import { api, type Category, type Phrase } from '../api'
import { PhraseCard } from '../components/PhraseCard'
import { message } from '../util'

export function Phrases() {
  const [data, setData] = useState<{ categories: Category[]; phrases: Phrase[] } | null>(null)
  const [cat, setCat] = useState('reactions')
  const [q, setQ] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    api.phrases().then(setData).catch((e) => setError(message(e)))
  }, [])

  if (!data) return error ? <p className="error">{error}</p> : <p className="muted">Loading…</p>
  const needle = q.trim().toLowerCase()
  const shown = data.phrases.filter((p) =>
    needle ? [p.ko, p.en, p.example, p.note].some((t) => t.toLowerCase().includes(needle)) : p.category === cat,
  )
  const about = data.categories.find((c) => c.key === cat)?.about

  return (
    <section>
      <input className="input search" type="search" aria-label="Search phrases" placeholder="Search in Korean or English" value={q} onChange={(e) => setQ(e.target.value)} />
      <div className="chips">
        {data.categories.map((c) => (
          <button key={c.key} className="chip" aria-pressed={!needle && c.key === cat} onClick={() => { setCat(c.key); setQ('') }}>
            <span lang="ko">{c.ko}</span> {c.en}
          </button>
        ))}
      </div>
      <p className="muted">{needle ? `${shown.length} found` : about}</p>
      <ul className="phrases">{shown.map((p) => <PhraseCard key={p.ko} phrase={p} />)}</ul>
    </section>
  )
}
