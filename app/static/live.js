export async function capture(shared, claims, update, ended, onAudio = () => {}) {
  const media = navigator.mediaDevices;
  if (
    !window.AudioWorkletNode ||
    !media?.getUserMedia ||
    (shared && !media.getDisplayMedia)
  ) {
    ended(
      "Capture unavailable. Use a current desktop browser on localhost or upload a file.",
    );
    return null;
  }
  let stream,
    context,
    socket,
    stopped = false;
  function stop(message = "Capture stopped.") {
    if (stopped) return;
    stopped = true;
    stream?.getTracks().forEach((t) => t.stop());
    context?.close();
    socket?.close();
    ended(message);
  }
  try {
    context = new AudioContext();
    await context.resume();
    const audio = {
      echoCancellation: false,
      autoGainControl: false,
      noiseSuppression: false,
      channelCount: 1,
    };
    stream = shared
      ? await media.getDisplayMedia({ video: true, audio })
      : await media.getUserMedia({ audio });
    const track = stream.getAudioTracks()[0];
    if (!track)
      throw Error(
        "No shared audio. Choose a tab and enable Share audio, or try the microphone.",
      );
    stream.getTracks().forEach((t) => (t.onended = () => stop()));
    await context.audioWorklet.addModule("/static/pcm.js");
    const source = context.createMediaStreamSource(stream);
    const worklet = new AudioWorkletNode(context, "capture");
    socket = new WebSocket("ws://" + location.host + "/live");
    socket.onclose = () => stop("Connection ended. Check the local server.");
    socket.onopen = () => {
      socket.send(encodeURIComponent(JSON.stringify(claims)));
      source.connect(worklet).connect(context.destination); // processor writes no output: silent
    };
    socket.onmessage = (e) => {
      if (!stopped) update(JSON.parse(e.data));
    };
    worklet.port.onmessage = (e) => {
      if (e.data.native) return onAudio({ native: e.data.native, rate: context.sampleRate });
      if (socket.bufferedAmount > 96000)
        stop("Local analysis fell behind. Please restart.");
      if (socket.readyState === 1) {
        socket.send(e.data.pcm.buffer);
        onAudio({ pcm: e.data.pcm });
      }
    };
    return () => stop();
  } catch (error) {
    stop(
      error.name === "NotAllowedError"
        ? "Permission declined. Allow audio in browser settings or upload a file."
        : error.message,
    );
    return null;
  }
}
