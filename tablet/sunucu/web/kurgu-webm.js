'use strict';
// GEL-016: real offline, browser-encoded WebM from KURGU-03 approved WAV cuts.
// This feature does NOT create an MP4, approve any delivery, upload or publish.

function kurguWebmMime() {
  if (typeof MediaRecorder === 'undefined' || typeof MediaRecorder.isTypeSupported !== 'function') {
    throw new Error('Bu cihazın tarayıcısında MediaRecorder video kaydı bulunmuyor.');
  }
  const mime = [
    'video/webm;codecs=vp8,opus',
    'video/webm;codecs=vp9,opus',
    'video/webm'
  ].find(type => MediaRecorder.isTypeSupported(type));
  if (!mime) throw new Error('Bu cihaz WebM video+ses kodlamasını desteklemiyor. MP4 üretildiği varsayılmayacak.');
  return mime;
}

function kurguWebmAvailable(canvas) {
  return Boolean(canvas && typeof canvas.captureStream === 'function' &&
    (window.AudioContext || window.webkitAudioContext) &&
    typeof window.MediaStream === 'function' &&
    typeof window.MediaRecorder !== 'undefined' &&
    typeof window.MediaRecorder.isTypeSupported === 'function' &&
    ['video/webm;codecs=vp8,opus','video/webm;codecs=vp9,opus','video/webm']
      .some(type => window.MediaRecorder.isTypeSupported(type)));
}

async function kurguRecordLocalWebm(canvas, audioUrl, draw, progress, signal) {
  const mime = kurguWebmMime();
  const Context = window.AudioContext || window.webkitAudioContext;
  if (!Context || !canvas || typeof canvas.captureStream !== 'function' ||
      typeof window.MediaStream !== 'function') {
    throw new Error('Bu WebView ses ve görüntüyü aynı WebM dosyasına kaydedemiyor.');
  }
  if (signal?.aborted) throw new Error('WebM dışa aktarma iptal edildi.');
  const context = new Context();
  const recordingAudio = document.createElement('audio');
  recordingAudio.src = audioUrl; // Already-approved, locally downloaded WAV blob: URL.
  recordingAudio.preload = 'auto';
  let canvasStream, joined, recorder, raf=0, timeout, chunks=[], bytes=0;
  let failure=null, started=false, frames=0;
  const MAX_BYTES=128*1024*1024;
  const MAX_WALL_MS=125000; // KURGU-03 WAV output is at most 120 seconds.
  const stop = reason => {
    if (reason && !failure) failure=reason;
    recordingAudio.pause();
    if (recorder && recorder.state !== 'inactive') recorder.stop();
  };
  const onAbort = () => stop(new Error('WebM dışa aktarma iptal edildi; yarım dosya kaydedilmedi.'));
  const onHidden = () => {
    if (document.hidden) stop(new Error('Ekran arka plana geçti; senkron kaybı riskinden dolayı kayıt iptal edildi.'));
  };
  try {
    const sound = context.createMediaElementSource(recordingAudio);
    const target = context.createMediaStreamDestination();
    sound.connect(target);          // Audio track encoded; microphone is never opened.
    sound.connect(context.destination); // Monitor only this local WAV during export.
    canvasStream = canvas.captureStream(24);
    const video = canvasStream.getVideoTracks();
    const audio = target.stream.getAudioTracks();
    if (video.length !== 1 || audio.length !== 1) {
      throw new Error('Gerçek video ve kaynak WAV sesi birlikte alınamadı; dosya üretilmedi.');
    }
    joined = new window.MediaStream([video[0],audio[0]]);
    recorder = new MediaRecorder(joined,{
      mimeType:mime,videoBitsPerSecond:1100000,audioBitsPerSecond:128000
    });
    const finish = new Promise((resolve,reject)=>{
      recorder.addEventListener('dataavailable',event=>{
        if (!event.data || !event.data.size) return;
        bytes+=event.data.size;
        if (bytes > MAX_BYTES) {
          stop(new Error('WebM çıktı 128 MB sınırını aştı; güvenli biçimde iptal edildi.'));
          return;
        }
        chunks.push(event.data);
      });
      recorder.addEventListener('error',()=>{
        stop(new Error('Tarayıcı video veya ses kodlayıcısı hata verdi.'));
      });
      recorder.addEventListener('stop',()=>{
        if (failure) return reject(failure);
        if (!started || !chunks.length || !bytes) {
          return reject(new Error('Ses bitmeden kodlayıcı durdu veya WebM kaydı boş geldi.'));
        }
        resolve({blob:new Blob(chunks,{type:'video/webm'}),
          mimeType:recorder.mimeType || mime,bytes,frames,
          has_video:true,has_audio:true,locally_recorded:true});
      });
    });
    recordingAudio.addEventListener('ended',()=>stop(),{once:true});
    recordingAudio.addEventListener('error',()=>
      stop(new Error('Yerel WAV sesi oynatılamadı; WebM çıkışı kaydedilmedi.')),{once:true});
    if (signal) signal.addEventListener('abort',onAbort,{once:true});
    document.addEventListener('visibilitychange',onHidden);
    const frame = () => {
      if (failure || recorder.state === 'inactive') return;
      draw(recordingAudio.currentTime);
      frames+=1;
      if (frames % 6 === 0 && typeof progress === 'function')
        progress(recordingAudio.currentTime,recordingAudio.duration);
      raf=requestAnimationFrame(frame);
    };
    draw(0);
    recorder.start(250);
    started=true;
    timeout=setTimeout(()=>stop(new Error(
      'Kayıt 125 saniyede tamamlanmadı; senkron doğrulanamadığı için iptal edildi.'
    )),MAX_WALL_MS);
    raf=requestAnimationFrame(frame);
    try {
      // Trigger resume and play together during the explicit user click.
      const resuming=context.resume(), playing=recordingAudio.play();
      await Promise.all([resuming,playing]);
      return await finish;
    } catch(error) {
      stop(error instanceof Error?error:new Error('Yerel ses kaydı başlatılamadı.'));
      await finish.catch(()=>{}); // Drain the final recorder event; no orphan reject.
      throw failure || error;
    }
  } finally {
    clearTimeout(timeout);
    cancelAnimationFrame(raf);
    document.removeEventListener('visibilitychange',onHidden);
    if (signal) signal.removeEventListener('abort',onAbort);
    recordingAudio.pause();
    recordingAudio.removeAttribute('src');
    recordingAudio.load();
    if (joined) joined.getTracks().forEach(track=>track.stop());
    if (canvasStream) canvasStream.getTracks().forEach(track=>track.stop());
    await context.close().catch(()=>{});
    chunks.length=0;
  }
}
