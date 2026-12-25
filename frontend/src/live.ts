export type Purpose = 'talk' | 'score'
export type Live = { finish: () => Promise<string | undefined>; cancel: () => void }

const PATIENCE = 8000

/**
 * Send the microphone to the backend while you speak, so the transcript is ready moments after you stop.
 * It's only a head start: whenever it can't deliver, `finish` gives undefined and the full recording is uploaded instead.
 */
export async function startLive(ctx: AudioContext, mic: AudioNode, purpose: Purpose): Promise<Live | null> {
  if (ctx.sampleRate !== 16000 || !ctx.audioWorklet) return null
  try {
    await ctx.audioWorklet.addModule('/pcm-worklet.js')
  } catch {
    return null
  }
  const tap = new AudioWorkletNode(ctx, 'pcm', { numberOfOutputs: 0, channelCount: 1, channelCountMode: 'explicit' })
  const ws = new WebSocket(`${location.origin.replace(/^http/, 'ws')}/api/speech/live?purpose=${purpose}`)
  const waiting: (ArrayBuffer | string)[] = []
  const send = (data: ArrayBuffer | string) => {
    if (ws.readyState === WebSocket.OPEN) ws.send(data)
    else if (ws.readyState === WebSocket.CONNECTING) waiting.push(data)
  }
  ws.onopen = () => waiting.splice(0).forEach((d) => ws.send(d))
  tap.port.onmessage = (e: MessageEvent<ArrayBuffer | null>) => send(e.data ?? 'end')
  mic.connect(tap)

  const heard = new Promise<string | undefined>((resolve) => {
    ws.onmessage = (e) => resolve(JSON.parse(e.data).text || undefined)
    ws.onclose = () => resolve(undefined)
  })
  return {
    finish: async () => {
      tap.port.postMessage('flush')
      const text = await Promise.race([heard, new Promise<undefined>((r) => setTimeout(r, PATIENCE))])
      ws.close()
      return text
    },
    cancel: () => ws.close(),
  }
}
