let ctx: AudioContext | null = null
let cut: (() => void) | null = null
let turn = 0
const clips = new Map<string, Promise<AudioBuffer>>()

/**
 * One audio output for the whole app, kept open. A new player per line makes the device restart each time,
 * which can crackle or swallow the first syllable.
 */
function output() {
  ctx ??= new AudioContext()
  if (ctx.state !== 'running') void ctx.resume()
  return ctx
}

async function decode(src: string): Promise<AudioBuffer> {
  const res = await fetch(src).catch(() => null)
  if (!res?.ok) {
    const detail = (await res?.json().catch(() => null))?.detail
    throw new Error(typeof detail === 'string' ? detail : "Couldn't load the audio. Is the backend running?")
  }
  return output().decodeAudioData(await res.arrayBuffer())
}

/** Load a clip fully before it's needed, so lines follow each other without gaps. */
export function preload(src: string): Promise<AudioBuffer> {
  let clip = clips.get(src)
  if (!clip) {
    clip = decode(src)
    clip.catch(() => clips.delete(src))
    clips.set(src, clip)
    if (clips.size > 60) clips.delete(clips.keys().next().value!)
  }
  return clip
}

/** Stop whatever is playing or about to play. */
export function stopAudio() {
  turn++
  cut?.()
  cut = null
}

/** Play one clip at a time. Resolves true when it ends, false if another clip (or stopAudio) cut it off. */
export async function play(src: string): Promise<boolean> {
  stopAudio()
  const mine = turn
  const out = output()
  // Recordings (blob:) are one-offs, so don't keep them.
  const buffer = await (src.startsWith('blob:') ? decode(src) : preload(src))
  if (mine !== turn) return false
  return new Promise((resolve) => {
    const source = out.createBufferSource()
    const gain = out.createGain()
    source.buffer = buffer
    source.connect(gain).connect(out.destination)
    source.onended = () => resolve(true)
    cut = () => {
      resolve(false)
      // A few milliseconds of fade avoids a click.
      gain.gain.setTargetAtTime(0, out.currentTime, 0.005)
      source.stop(out.currentTime + 0.03)
    }
    source.start()
  })
}

/** Score → color band used across the UI. */
export const band = (s: number) => (s >= 80 ? 'good' : s >= 60 ? 'ok' : 'bad')

export const message = (e: unknown) => (e instanceof Error ? e.message : String(e))

/** Compare Korean typed answers ignoring spacing and punctuation. */
export const normalize = (s: string) => s.normalize('NFC').replace(/[^\p{L}\p{N}]/gu, '').toLowerCase()

/** The first speaker keeps the main voice, everyone else gets the second one. */
export const voiceOf = (lines: { speaker: string }[], speaker: string): 'a' | 'b' =>
  !speaker || speaker === lines[0]?.speaker ? 'a' : 'b'
