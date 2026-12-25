import { useEffect, useState } from 'react'
import { api, ttsUrl, type Attempt, type Voice } from '../api'
import { message, play } from '../util'
import { MicButton } from './MicButton'
import { ScoredResult } from './ScoredResult'

type Props = { reference: string; lessonId?: number; voice?: Voice; onScored?: (a: Attempt) => void }

/** Record yourself saying `reference`, get scored, compare with the native audio. */
export function ShadowPanel({ reference, lessonId, voice, onScored }: Props) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState<Attempt | null>(null)
  const [mine, setMine] = useState<string | null>(null)

  useEffect(() => () => void (mine && URL.revokeObjectURL(mine)), [mine])

  async function submit(wav: Blob, heard?: string) {
    setMine(URL.createObjectURL(wav))
    setBusy(true)
    setError('')
    try {
      const a = await api.assess(wav, reference, lessonId, heard)
      setAttempt(a)
      onScored?.(a)
    } catch (e) {
      setError(message(e))
    } finally {
      setBusy(false)
    }
  }

  const listen = (src: string) => play(src).catch((e) => setError(message(e)))

  return (
    <div className="shadow">
      <div className="row">
        <MicButton purpose="score" onWav={submit} disabled={busy} maxSeconds={20} label={busy ? 'Scoring…' : attempt ? 'Try again' : 'Say it'} />
        {mine && (
          <div className="compare">
            <button className="btn ghost small" onClick={() => listen(mine)}>Hear me</button>
            <button className="btn ghost small" onClick={() => listen(ttsUrl(reference, 100, voice))}>Hear native</button>
          </div>
        )}
      </div>
      {error && <p className="error small" role="alert">{error}</p>}
      {attempt && !busy && <ScoredResult attempt={attempt} />}
    </div>
  )
}
