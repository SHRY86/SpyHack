class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.buffer = new Int16Array(16000);
    this.index = 0;
    this.phase = 0;
  }
  process(inputs) {
    const channel = inputs[0]?.[0];
    if (!channel) return true;
    for (const sample of channel) {
      this.phase += 16000;
      if (this.phase >= sampleRate) {
        this.phase -= sampleRate;
        this.buffer[this.index++] = Math.round(
          Math.min(1, Math.max(-1, sample)) * 32767,
        );
        if (this.index === 16000) {
          this.port.postMessage(this.buffer);
          this.index = 0;
        }
      }
    }
    return true;
  }
}
registerProcessor("capture", Capture);
