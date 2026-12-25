import { useEffect, useRef, useState } from 'react'
import { startLive, type Live, type Purpose } from './live'

/** Decode any browser recording, downmix + resample to 16 kHz mono, encode as 16-bit PCM WAV (what Azure wants). */
export async function toWav16k(blob: Blob): Promise<Blob> {
  const ctx = new AudioContext()
  const decoded = await ctx.decodeAudioData(await blob.arrayBuffer())
  await ctx.close()
  const rate = 16000
  const offline = new OfflineAudioContext(1, Math.ceil(decoded.duration * rate), rate)
  const src = offline.createBufferSource()
  src.buffer = decoded
  src.connect(offline.destination)
  src.start()
  const samples = (await offline.startRendering()).getChannelData(0)

  const buf = new ArrayBuffer(44 + samples.length * 2)
  const v = new DataView(buf)
  const str = (o: number, s: string) => [...s].forEach((c, i) => v.setUint8(o + i, c.charCodeAt(0)))
  str(0, 'RIFF')
  v.setUint32(4, 36 + samples.length * 2, true)
  str(8, 'WAVE')
  str(12, 'fmt ')
  v.setUint32(16, 16, true)
  v.setUint16(20, 1, true) // PCM
  v.setUint16(22, 1, true) // mono
  v.setUint32(24, rate, true)
  v.setUint32(28, rate * 2, true)
  v.setUint16(32, 2, true)
  v.setUint16(34, 16, true)
  str(36, 'data')
  v.setUint32(40, samples.length * 2, true)
  samples.forEach((s, i) => v.setInt16(44 + i * 2, Math.max(-1, Math.min(1, s)) * 0x7fff, true))
  return new Blob([buf], { type: 'audio/wav' })
}

/** Prefer a 16 kHz context, which live transcription needs. Firefox can't connect a microphone to one, so it goes without. */
function listenTo(stream: MediaStream): [AudioContext, MediaStreamAudioSourceNode] {
  const slim = new AudioContext({ sampleRate: 16000 })
  try {
    return [slim, slim.createMediaStreamSource(stream)]
  } catch {
    void slim.close()
    const ctx = new AudioContext()
    return [ctx, ctx.createMediaStreamSource(stream)]
  }
}

/** Click-to-start / click-to-stop mic recorder. Hands a 16 kHz WAV (and the live transcript, if it worked) to `onWav`, and stops by itself at `maxSeconds`. */
export function useRecorder(onWav: (wav: Blob, heard?: string) => void, maxSeconds: number, purpose: Purpose) {
  const [recording, setRecording] = useState(false)
  /** Between stopping and handing over the recording. */
  const [finishing, setFinishing] = useState(false)
  const [level, setLevel] = useState(0)
  const [seconds, setSeconds] = useState(0)
  const [error, setError] = useState('')
  const cleanup = useRef<(() => void) | null>(null)
  const rec = useRef<MediaRecorder | null>(null)
  const handler = useRef(onWav)
  const mounted = useRef(true)

  useEffect(() => {
    handler.current = onWav
  }, [onWav])
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
      cleanup.current?.()
    }
  }, [])

  async function start() {
    setError('')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } })
      if (!mounted.current) return stream.getTracks().forEach((t) => t.stop())
      const r = new MediaRecorder(stream)
      const chunks: Blob[] = []
      const [ctx, source] = listenTo(stream)
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 512
      source.connect(analyser)
      const live: Live | null = await startLive(ctx, source, purpose)
      const wave = new Float32Array(analyser.fftSize)
      if (!mounted.current) {
        live?.cancel()
        stream.getTracks().forEach((t) => t.stop())
        return void ctx.close()
      }
      const began = performance.now()

      const timer = setInterval(() => {
        analyser.getFloatTimeDomainData(wave)
        setLevel(Math.min(1, Math.sqrt(wave.reduce((a, v) => a + v * v, 0) / wave.length) * 6))
        const s = (performance.now() - began) / 1000
        setSeconds(s)
        if (s >= maxSeconds) stop()
      }, 80)
      cleanup.current = () => {
        clearInterval(timer)
        stream.getTracks().forEach((t) => t.stop())
        void ctx.close()
        cleanup.current = null
        if (r.state === 'recording') r.stop() // left the page mid-sentence
      }
      r.ondataavailable = (e) => chunks.push(e.data)
      r.onstop = async () => {
        if (!mounted.current) {
          live?.cancel()
          return cleanup.current?.()
        }
        setRecording(false)
        setLevel(0)
        setFinishing(true)
        // Ask for the last audio before cleanup closes the context it comes from.
        const heard = live?.finish()
        stream.getTracks().forEach((t) => t.stop())
        try {
          const [wav, text] = await Promise.all([toWav16k(new Blob(chunks, { type: r.mimeType })), heard])
          if (mounted.current) handler.current(wav, text)
        } catch {
          setError("Couldn't read that recording. Please try again.")
        } finally {
          cleanup.current?.()
          setFinishing(false)
        }
      }
      r.start()
      rec.current = r
      setSeconds(0)
      setRecording(true)
    } catch (e) {
      const denied = e instanceof DOMException && e.name === 'NotAllowedError'
      setError(denied ? 'Microphone access is blocked. Allow it in your browser and try again.' : "Couldn't open the microphone.")
    }
  }

  function stop() {
    if (rec.current?.state === 'recording') rec.current.stop()
  }

  return { recording, finishing, level, seconds, error, start, stop }
}
