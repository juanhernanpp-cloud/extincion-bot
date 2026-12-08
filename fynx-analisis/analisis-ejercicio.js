// FYNX — Pantalla "Analiza tu técnica": conecta la cámara / video con MediaPipe
// Pose y con el analizador de ejercicios (exercise-analyzer.js).
import { EXERCISES, createAnalyzer } from './exercise-analyzer.js';

const MP_VERSION = '1.3.0';
const CFG = {
  lib: `https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@${MP_VERSION}/vision_bundle.mjs`,
  wasm: `https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@${MP_VERSION}/wasm`,
  model: 'https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task',
  ...(window.FYNX_MEDIAPIPE || {}),
};

const $ = (id) => document.getElementById(id);
const els = {
  setup: $('setup'), stage: $('stage'), result: $('result'),
  chips: $('exerciseChips'), hint: $('cameraHint'),
  btnCamera: $('btnCamera'), file: $('videoFile'), voice: $('voiceToggle'),
  view: $('view'), video: $('video'), canvas: $('overlay'), loading: $('loading'),
  repCount: $('repCount'), cue: $('cue'), repFlash: $('repFlash'),
  btnFlip: $('btnFlip'), btnStop: $('btnStop'), btnAgain: $('btnAgain'),
  scoreRing: $('scoreRing'), scorePct: $('scorePct'), scoreTitle: $('scoreTitle'), scoreText: $('scoreText'),
  tips: $('tips'), repList: $('repList'),
};

let exerciseId = 'sentadilla';
let mp = null;            // módulo de MediaPipe
let landmarker = null;    // PoseLandmarker
let analyzer = null;
let stream = null;
let facing = 'user';
let running = false;
let lastTs = -1;
let objectUrl = null;

// ---------- Paso 1 ----------

function renderChips() {
  els.chips.innerHTML = '';
  for (const [id, ex] of Object.entries(EXERCISES)) {
    const b = document.createElement('button');
    b.className = 'ae-chip';
    b.type = 'button';
    b.role = 'radio';
    b.textContent = ex.nombre;
    b.setAttribute('aria-checked', String(id === exerciseId));
    b.onclick = () => { exerciseId = id; renderChips(); };
    els.chips.append(b);
  }
  els.hint.textContent = '📐 ' + EXERCISES[exerciseId].camara;
}

let landmarkerPromise = null;
function loadLandmarker() {
  landmarkerPromise ??= createLandmarker().catch((e) => { landmarkerPromise = null; throw e; });
  return landmarkerPromise;
}

async function createLandmarker() {
  mp ??= await import(CFG.lib);
  const fileset = await mp.FilesetResolver.forVisionTasks(CFG.wasm);
  const opts = (delegate) => ({
    baseOptions: { modelAssetPath: CFG.model, delegate },
    runningMode: 'VIDEO',
    numPoses: 1,
  });
  try {
    landmarker = await mp.PoseLandmarker.createFromOptions(fileset, opts('GPU'));
  } catch {
    landmarker = await mp.PoseLandmarker.createFromOptions(fileset, opts('CPU'));
  }
  return landmarker;
}

// ---------- Paso 2 ----------

function showStage() {
  els.setup.hidden = true;
  els.result.hidden = true;
  els.stage.hidden = false;
  els.loading.hidden = false;
  els.loading.textContent = 'Cargando el detector de postura…';
  els.repCount.textContent = '0';
  els.cue.hidden = true;
  els.repFlash.hidden = true;
}

async function startCamera() {
  showStage();
  els.btnFlip.hidden = false;
  try {
    await openStream();
    await loadLandmarker();
    begin(true);
  } catch (err) {
    fail(err.name === 'NotAllowedError'
      ? 'Necesitamos permiso para usar la cámara. Actívalo en los ajustes del navegador.'
      : 'No pudimos abrir la cámara: ' + err.message);
  }
}

async function openStream() {
  stream?.getTracks().forEach((t) => t.stop());
  stream = await navigator.mediaDevices.getUserMedia({
    video: { facingMode: facing, width: { ideal: 1280 }, height: { ideal: 720 } },
    audio: false,
  });
  els.video.srcObject = stream;
  els.video.src = '';
  els.view.classList.toggle('ae-mirror', facing === 'user');
  await els.video.play();
}

async function startFile(file) {
  showStage();
  els.btnFlip.hidden = true;
  els.view.classList.remove('ae-mirror');
  try {
    if (objectUrl) URL.revokeObjectURL(objectUrl);
    objectUrl = URL.createObjectURL(file);
    els.video.srcObject = null;
    els.video.src = objectUrl;
    await new Promise((ok, ko) => { els.video.onloadeddata = ok; els.video.onerror = () => ko(new Error('formato de video no soportado')); });
    await loadLandmarker();
    els.video.onended = () => finish();
    begin(false);
    await els.video.play();
  } catch (err) {
    fail('No pudimos leer el video: ' + err.message);
  }
}

function begin(live) {
  els.loading.hidden = true;
  const { videoWidth: w, videoHeight: h } = els.video;
  els.canvas.width = w;
  els.canvas.height = h;
  analyzer = createAnalyzer(exerciseId, { aspect: w / h });
  lastTs = -1;
  running = true;
  speak(live ? `Listo. ${EXERCISES[exerciseId].nombre}. Empieza cuando quieras.` : null);
  loop();
}

const draw = () => {
  const ctx = els.canvas.getContext('2d');
  const du = new mp.DrawingUtils(ctx);
  return (landmarks, color) => {
    ctx.clearRect(0, 0, els.canvas.width, els.canvas.height);
    if (!landmarks) return;
    du.drawConnectors(landmarks, mp.PoseLandmarker.POSE_CONNECTIONS, { color, lineWidth: 4 });
    du.drawLandmarks(landmarks, { color: '#ffffff', fillColor: color, radius: 4 });
  };
};

function loop() {
  const paint = draw();
  let lastCue = null;
  let skeletonColor = '#9aa4b2';

  const tick = () => {
    if (!running) return;
    const v = els.video;
    if (v.readyState >= 2) {
      // El timestamp debe crecer siempre; en videos usamos el tiempo del propio video.
      let ts = v.srcObject ? performance.now() : v.currentTime * 1000;
      if (ts <= lastTs) ts = lastTs + 1;
      lastTs = ts;

      const res = landmarker.detectForVideo(v, ts);
      const lm = res.landmarks?.[0] ?? null;
      const out = analyzer.update(lm, ts);

      if (out.rep) {
        skeletonColor = out.rep.ok ? '#22c55e' : '#f59e0b';
        showRep(out.rep);
      }
      paint(lm, skeletonColor);
      els.repCount.textContent = out.reps;

      if (out.cue !== lastCue) {
        lastCue = out.cue;
        els.cue.hidden = !out.cue;
        els.cue.textContent = out.cue ?? '';
      }
    }
    if ('requestVideoFrameCallback' in HTMLVideoElement.prototype) v.requestVideoFrameCallback(tick);
    else requestAnimationFrame(tick);
  };
  tick();
}

let flashTimer;
function showRep(rep) {
  els.repFlash.hidden = false;
  els.repFlash.className = 'ae-repflash ' + (rep.ok ? 'is-ok' : 'is-warn');
  els.repFlash.textContent = rep.ok ? `✅ Rep ${rep.n}: ¡bien hecha!` : `⚠️ Rep ${rep.n}: ${rep.problems[0].msg}`;
  clearTimeout(flashTimer);
  flashTimer = setTimeout(() => (els.repFlash.hidden = true), 3500);
  speak(rep.ok ? String(rep.n) : `${rep.n}. ${shortMsg(rep.problems[0].msg)}`);
}

// Para la voz basta con la primera frase ("Baja más", "Mantén el pecho arriba"…)
const shortMsg = (m) => m.split(/[:.]/)[0];

function speak(text) {
  if (!text || !els.voice.checked || !('speechSynthesis' in window)) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = 'es-ES';
  u.rate = 1.05;
  speechSynthesis.speak(u);
}

function stopMedia() {
  running = false;
  stream?.getTracks().forEach((t) => t.stop());
  stream = null;
  els.video.pause();
}

function fail(msg) {
  stopMedia();
  els.loading.hidden = false;
  els.loading.textContent = msg;
}

// ---------- Paso 3 ----------

function finish() {
  if (!analyzer) return;
  stopMedia();
  const s = analyzer.summary();
  els.stage.hidden = true;
  els.result.hidden = false;

  els.scorePct.textContent = `${s.porcentaje}%`;
  els.scoreRing.style.setProperty('--pct', s.porcentaje);
  els.scoreRing.dataset.level = s.porcentaje >= 80 ? 'good' : s.porcentaje >= 50 ? 'mid' : 'low';

  if (!s.total) {
    els.scoreTitle.textContent = 'No detectamos repeticiones';
    els.scoreText.textContent = 'Revisa que se vea tu cuerpo completo y de lado, con buena luz, e inténtalo de nuevo.';
  } else {
    els.scoreTitle.textContent = `${s.buenas} de ${s.total} repeticiones bien hechas`;
    els.scoreText.textContent = s.porcentaje >= 80
      ? '¡Muy buena técnica! Sigue así.'
      : s.porcentaje >= 50 ? 'Vas bien, pero hay detalles que corregir.' : 'Conviene ajustar la técnica antes de subir peso o volumen.';
  }

  for (const list of [els.tips, els.repList]) {
    list.hidden = list.previousElementSibling.hidden = !s.total;
  }
  els.tips.innerHTML = '';
  if (s.total && !s.errores.length) els.tips.innerHTML = '<li class="is-ok">Sin errores detectados 💪</li>';
  for (const e of s.errores) {
    const li = document.createElement('li');
    li.innerHTML = `<strong></strong><span></span>`;
    li.querySelector('strong').textContent = `En ${e.veces} de ${s.total} reps`;
    li.querySelector('span').textContent = e.consejo;
    els.tips.append(li);
  }

  els.repList.innerHTML = '';
  for (const r of s.reps) {
    const li = document.createElement('li');
    li.className = r.ok ? 'is-ok' : 'is-warn';
    li.textContent = r.ok ? 'Correcta' : r.problems.map((p) => shortMsg(p.msg)).join(' · ');
    els.repList.append(li);
  }

  // Evento para que la app guarde el resultado en el historial del cliente si quiere.
  window.dispatchEvent(new CustomEvent('fynx:analisis', { detail: { ...s, ejercicioId: exerciseId, fecha: new Date().toISOString() } }));
  speak(s.total ? `${s.buenas} de ${s.total} bien hechas.` : null);
}

// ---------- Eventos ----------

els.btnCamera.onclick = startCamera;
els.file.onchange = () => { const f = els.file.files[0]; els.file.value = ''; if (f) startFile(f); };
els.btnStop.onclick = () => (running ? finish() : backToSetup());
els.btnFlip.onclick = async () => { facing = facing === 'user' ? 'environment' : 'user'; await openStream(); };
els.btnAgain.onclick = backToSetup;

function backToSetup() {
  stopMedia();
  analyzer = null;
  els.stage.hidden = true;
  els.result.hidden = true;
  els.setup.hidden = false;
}

renderChips();
// Precarga el modelo en segundo plano para que arranque más rápido.
loadLandmarker().catch(() => {});
