import {decode} from "./viewer.js";

export async function stream(options, progress, status) {
  const response = await fetch("/stream", options);
  if (!response.ok) throw Error((await response.json()).detail);
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "", audio, bins;
  while (true) {
    const {value,done} = await reader.read();
    if (done) throw Error("Analysis interrupted. Check the local server and retry.");
    buffer += value;
    let end;
    while ((end = buffer.indexOf("\n")) >= 0) {
      const msg = JSON.parse(buffer.slice(0,end));
      buffer = buffer.slice(end+1);
      if (msg.error) throw Error(msg.error);
      if (msg.result) return {...msg.result,viewer:{audio,bins}};
      progress.value = msg.percent;
      status.textContent = msg.label + " · " + Math.floor(msg.percent) + "%";
      if (!msg.part) continue;
      const chunk = decode(msg.part.audio);
      if (msg.start === 0) {
        audio = new Uint8Array(44 + 2*msg.length);
        bins = new Uint8Array((Math.floor(msg.length/256)+1)*256);
        audio.set(chunk.subarray(0,44));
        const view = new DataView(audio.buffer);
        view.setUint32(4,36+2*msg.length,true);
        view.setUint32(40,2*msg.length,true);
      }
      audio.set(chunk.subarray(44),44+2*msg.start);
      bins.set(decode(msg.part.bins),msg.start);
    }
  }
}
