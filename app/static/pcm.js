// Emits one second of 16 kHz PCM16 for the server (box-filtered to limit aliasing)
// and native-rate float blocks for the full-band spectrogram.
class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.buffer = new Int16Array(16000);
    this.index = 0;
    this.phase = 0;
    this.sum = 0;
    this.count = 0;
    this.native = new Float32Array(2048);
    this.n = 0;
  }
  process(inputs) {
    const channel = inputs[0]?.[0];
    if (!channel) return true;
    for (const sample of channel) {
      this.native[this.n++] = sample;
      if (this.n === this.native.length) {
        this.port.postMessage({ native: this.native.slice() });
        this.n = 0;
      }
      this.sum += sample;
      this.count++;
      this.phase += 16000;
      if (this.phase >= sampleRate) {
        this.phase -= sampleRate;
        const v = this.sum / this.count;
        this.sum = this.count = 0;
        this.buffer[this.index++] = Math.round(Math.min(1, Math.max(-1, v)) * 32767);
        if (this.index === 16000) {
          this.port.postMessage({ pcm: this.buffer.slice() });
          this.index = 0;
        }
      }
    }
    return true;
  }
}
registerProcessor("capture", Capture);
