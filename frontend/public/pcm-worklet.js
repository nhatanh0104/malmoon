// Passes the microphone on as 100 ms blocks of 16-bit PCM. Any message means "hand over the rest", answered with null at the end.
class Pcm extends AudioWorkletProcessor {
  constructor() {
    super()
    this.block = new Int16Array(1600)
    this.used = 0
    this.port.onmessage = () => {
      if (this.used) this.port.postMessage(this.block.slice(0, this.used).buffer)
      this.used = 0
      this.port.postMessage(null)
    }
  }

  process([input]) {
    for (const v of input[0] ?? []) {
      this.block[this.used++] = Math.max(-1, Math.min(1, v)) * 0x7fff
      if (this.used === this.block.length) {
        this.port.postMessage(this.block.slice().buffer)
        this.used = 0
      }
    }
    return true
  }
}
registerProcessor('pcm', Pcm)
