import { useState } from 'react'
import { api, type Phrase } from '../api'
import { message } from '../util'
import { AudioButton } from './AudioButton'
import { Icon } from './Icon'
import { ShadowPanel } from './ShadowPanel'

const REGISTER = { casual: '반말, friends only', polite: '존댓말, polite', any: 'With anyone' }

export function PhraseCard({ phrase: p }: { phrase: Phrase }) {
  const [open, setOpen] = useState(false)
  const [saved, setSaved] = useState(p.saved)
  const [error, setError] = useState('')

  async function save() {
    try {
      await api.addCards([{ ko: p.ko, en: p.en, example: p.example }], `phrases: ${p.category}`)
      setSaved(true)
    } catch (e) {
      setError(message(e))
    }
  }

  return (
    <li className="phrase">
      <div className="phrase-head">
        <AudioButton text={p.ko} />
        <div className="grow">
          <strong className="phrase-ko" lang="ko">{p.ko}</strong>
          <div>{p.en}</div>
        </div>
        <span className={`register ${p.register}`}>{REGISTER[p.register]}</span>
      </div>
      <p className="example">
        <AudioButton text={p.example} />
        <span><span lang="ko">{p.example}</span><br /><span className="muted small">{p.example_en}</span></span>
      </p>
      <p className="small note">{p.note}</p>
      <div className="row">
        <button className="btn ghost small" aria-expanded={open} onClick={() => setOpen(!open)}>
          <Icon name="mic" size={16} /> {open ? 'Close' : 'Say the example'}
        </button>
        <button className="btn ghost small" onClick={save} disabled={saved}>
          <Icon name={saved ? 'check' : 'plus'} size={16} /> {saved ? 'In your cards' : 'Save card'}
        </button>
      </div>
      {error && <p className="error small">{error}</p>}
      {open && <ShadowPanel reference={p.example} />}
    </li>
  )
}
