import { useRecorder } from '../audio'
import type { Purpose } from '../live'
import { stopAudio } from '../util'
import { Icon } from './Icon'

type Props = {
  onWav: (wav: Blob, heard?: string) => void
  onStart?: () => void
  disabled?: boolean
  label?: string
  maxSeconds?: number
  /** Show time left instead of time used. */
  countdown?: boolean
  /** `score` when the result is graded against a script. */
  purpose?: Purpose
}

const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`

export function MicButton({ onWav, onStart, disabled, label = 'Speak', maxSeconds = 60, countdown, purpose = 'talk' }: Props) {
  const { recording, finishing, level, seconds, error, start, stop } = useRecorder(onWav, maxSeconds, purpose)

  function toggle() {
    if (recording) return stop()
    stopAudio()
    onStart?.()
    void start()
  }

  return (
    <div className="mic-wrap">
      <button
        type="button"
        className={recording ? 'mic live' : 'mic'}
        style={{ '--level': level } as React.CSSProperties}
        onClick={toggle}
        disabled={(disabled || finishing) && !recording}
        aria-label={recording ? 'Stop recording' : label}
      >
        <Icon name={recording ? 'stop' : 'mic'} size={26} />
      </button>
      <span className="mic-label">
        {recording ? `${clock(countdown ? Math.max(0, maxSeconds - seconds) : seconds)}, tap to finish` : finishing ? 'One moment…' : label}
      </span>
      {error && <span className="error small" role="alert">{error}</span>}
    </div>
  )
}
