import { useState } from 'react'
import { ttsUrl, type Voice } from '../api'
import { message, play } from '../util'
import { Icon } from './Icon'

export function AudioButton({ text, slow = false, voice }: { text: string; slow?: boolean; voice?: Voice }) {
  const [on, setOn] = useState(false)
  const [error, setError] = useState('')

  async function click() {
    setOn(true)
    setError('')
    try {
      await play(ttsUrl(text, slow ? 75 : 100, voice))
    } catch (e) {
      setError(message(e))
    } finally {
      setOn(false)
    }
  }

  return (
    <button
      type="button"
      className={`icon-btn ${on ? 'on' : ''} ${error ? 'failed' : ''}`}
      title={error || (slow ? 'Play slowly' : 'Play')}
      aria-label={slow ? `Play slowly: ${text}` : `Play: ${text}`}
      onClick={click}
    >
      {slow ? <span className="slow">느림</span> : <Icon name="play" size={18} />}
    </button>
  )
}
