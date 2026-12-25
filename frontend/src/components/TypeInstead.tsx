import { useState } from 'react'

/** Text fallback for when speaking isn't possible. */
export function TypeInstead({ onSend, disabled }: { onSend: (text: string) => void; disabled?: boolean }) {
  const [text, setText] = useState('')
  return (
    <form
      className="type-instead"
      onSubmit={(e) => {
        e.preventDefault()
        if (!text.trim()) return
        onSend(text.trim())
        setText('')
      }}
    >
      <input className="input" lang="ko" aria-label="Type your reply in Korean" placeholder="Or type in Korean" value={text} onChange={(e) => setText(e.target.value)} />
      <button className="btn ghost" disabled={disabled || !text.trim()}>Send</button>
    </form>
  )
}
