// Pruebas con esqueletos sintéticos: node --test fynx-analisis/test/
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createAnalyzer, LM, angle } from '../exercise-analyzer.js';

const rad = (d) => (d * Math.PI) / 180;
const pt = (x, y, visibility = 0.99) => ({ x, y, z: 0, visibility });

function blank() {
  return Array.from({ length: 33 }, () => pt(0, 0, 0.1));
}

// Sentadilla vista de lado (persona mirando a la derecha). kneeDeg = ángulo de rodilla.
function squatPose(kneeDeg, torsoLean = 20) {
  const lm = blank();
  const L = 0.2;
  const half = (180 - kneeDeg) / 2;
  const ankle = pt(0.5, 0.9);
  const knee = pt(ankle.x + L * Math.sin(rad(half)), ankle.y - L * Math.cos(rad(half)));
  const hip = pt(knee.x - L * Math.sin(rad(half)), knee.y - L * Math.cos(rad(half)));
  const shoulder = pt(hip.x + 0.25 * Math.sin(rad(torsoLean)), hip.y - 0.25 * Math.cos(rad(torsoLean)));
  lm[LM.L_ANKLE] = ankle; lm[LM.L_KNEE] = knee; lm[LM.L_HIP] = hip; lm[LM.L_SHOULDER] = shoulder;
  return lm;
}

// Flexión vista de lado. elbowDeg = ángulo de codo, sag = desplazamiento de cadera (+ abajo).
function pushupPose(elbowDeg, sag = 0) {
  const lm = blank();
  const wrist = pt(0.3, 0.8);
  const upper = 0.12, fore = 0.12;
  // Antebrazo vertical; el brazo se abre según el ángulo del codo
  const elbow = pt(wrist.x, wrist.y - fore);
  const a = rad(180 - elbowDeg);
  const shoulder = pt(elbow.x + upper * Math.sin(a), elbow.y - upper * Math.cos(a));
  const ankle = pt(0.85, 0.78);
  const hip = pt((shoulder.x + ankle.x) / 2, (shoulder.y + ankle.y) / 2 + sag);
  lm[LM.L_WRIST] = wrist; lm[LM.L_ELBOW] = elbow; lm[LM.L_SHOULDER] = shoulder;
  lm[LM.L_HIP] = hip; lm[LM.L_ANKLE] = ankle;
  return lm;
}

// Simula N repeticiones: baja de `top` a `bottom` y vuelve, a 30 fps.
function run(analyzer, poseFn, reps, { top, bottom, frames = 30, extra = () => [] }) {
  let t = 0;
  const events = [];
  const step = (v) => { const r = analyzer.update(poseFn(v, ...extra(v)), (t += 33)); if (r.rep) events.push(r.rep); };
  for (let i = 0; i < 10; i++) step(top);
  for (let n = 0; n < reps; n++) {
    for (let f = 0; f <= frames; f++) step(top + ((bottom - top) * f) / frames);
    for (let f = 0; f <= frames; f++) step(bottom + ((top - bottom) * f) / frames);
    for (let i = 0; i < 10; i++) step(top);
  }
  return events;
}

test('el generador de sentadilla produce el ángulo pedido', () => {
  const lm = squatPose(90);
  assert.ok(Math.abs(angle(lm[LM.L_HIP], lm[LM.L_KNEE], lm[LM.L_ANKLE]) - 90) < 0.5);
});

test('sentadillas profundas y con pecho arriba: todas correctas', () => {
  const a = createAnalyzer('sentadilla');
  const reps = run(a, squatPose, 5, { top: 175, bottom: 80 });
  assert.equal(reps.length, 5);
  assert.ok(reps.every((r) => r.ok), JSON.stringify(reps.map((r) => r.problems)));
  assert.equal(a.summary().porcentaje, 100);
});

test('sentadillas a medias: cuentan pero piden más profundidad', () => {
  const a = createAnalyzer('sentadilla');
  const reps = run(a, squatPose, 3, { top: 175, bottom: 115 });
  assert.equal(reps.length, 3);
  assert.ok(reps.every((r) => r.problems.some((p) => p.id === 'profundidad')));
  assert.equal(a.summary().errores[0].id, 'profundidad');
});

test('sentadilla con el torso muy inclinado: aviso de espalda', () => {
  const a = createAnalyzer('sentadilla');
  const reps = run(a, squatPose, 2, { top: 175, bottom: 85, extra: (v) => [v < 120 ? 65 : 20] });
  assert.equal(reps.length, 2);
  assert.ok(reps.every((r) => r.problems.some((p) => p.id === 'espalda')));
});

test('un amago (bajar poco y volver) no cuenta como repetición', () => {
  const a = createAnalyzer('sentadilla');
  const reps = run(a, squatPose, 2, { top: 175, bottom: 140 });
  assert.equal(reps.length, 0);
});

test('si no se ve el cuerpo, avisa y no cuenta', () => {
  const a = createAnalyzer('sentadilla');
  const r = a.update(blank(), 100);
  assert.equal(r.visible, false);
  assert.match(r.cue, /cuerpo/);
});

test('flexiones bien hechas', () => {
  const a = createAnalyzer('flexion');
  const reps = run(a, pushupPose, 4, { top: 170, bottom: 80 });
  assert.equal(reps.length, 4);
  assert.ok(reps.every((r) => r.ok), JSON.stringify(reps.map((r) => r.problems)));
});

test('flexiones con la cadera caída', () => {
  const a = createAnalyzer('flexion');
  const reps = run(a, pushupPose, 3, { top: 170, bottom: 80, extra: () => [0.06] });
  assert.equal(reps.length, 3);
  const p = reps[0].problems.find((x) => x.id === 'cuerpo');
  assert.ok(p);
  assert.match(p.msg, /cadera se te cae/);
});

test('flexiones con la cadera levantada', () => {
  const a = createAnalyzer('flexion');
  const reps = run(a, pushupPose, 2, { top: 170, bottom: 80, extra: () => [-0.06] });
  assert.match(reps[0].problems.find((x) => x.id === 'cuerpo').msg, /No subas la cadera/);
});

test('flexiones cortas: piden bajar más', () => {
  const a = createAnalyzer('flexion');
  const reps = run(a, pushupPose, 3, { top: 170, bottom: 110 });
  assert.equal(reps.length, 3);
  assert.ok(reps.every((r) => r.problems.some((p) => p.id === 'profundidad')));
});

test('flexión sin extender los brazos antes de volver a bajar: incompleta', () => {
  const a = createAnalyzer('flexion');
  let t = 0;
  const reps = [];
  const go = (from, to, n = 20) => { for (let f = 0; f <= n; f++) { const r = a.update(pushupPose(from + ((to - from) * f) / n), (t += 33)); if (r.rep) reps.push(r.rep); } };
  go(170, 170, 10);
  go(170, 80); go(80, 130); // sube solo hasta 130°
  go(130, 80); go(80, 170); // segunda repetición completa
  assert.equal(reps.length, 2);
  assert.ok(reps[0].problems.some((p) => p.id === 'incompleta'));
  assert.ok(reps[1].ok);
});
