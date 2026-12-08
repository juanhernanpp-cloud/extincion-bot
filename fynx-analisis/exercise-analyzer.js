// FYNX — Analizador de técnica de ejercicios.
// Módulo puro (sin DOM ni cámara): recibe los 33 puntos del cuerpo que entrega
// MediaPipe Pose por cada fotograma y devuelve repeticiones, fase y correcciones.
// Así se puede probar en Node y reutilizar en cualquier pantalla de la app.

// Índices de MediaPipe Pose
export const LM = {
  NOSE: 0,
  L_SHOULDER: 11, R_SHOULDER: 12,
  L_ELBOW: 13, R_ELBOW: 14,
  L_WRIST: 15, R_WRIST: 16,
  L_HIP: 23, R_HIP: 24,
  L_KNEE: 25, R_KNEE: 26,
  L_ANKLE: 27, R_ANKLE: 28,
};

const MIN_VISIBILITY = 0.5;

// ---------- Geometría ----------

// Ángulo ABC en grados (vértice en B).
export function angle(a, b, c) {
  const abx = a.x - b.x, aby = a.y - b.y;
  const cbx = c.x - b.x, cby = c.y - b.y;
  const dot = abx * cbx + aby * cby;
  const mag = Math.hypot(abx, aby) * Math.hypot(cbx, cby);
  if (!mag) return NaN;
  return (Math.acos(Math.max(-1, Math.min(1, dot / mag))) * 180) / Math.PI;
}

// Inclinación del segmento (desde → hasta) respecto a la vertical, en grados.
export function leanFromVertical(from, to) {
  const dx = to.x - from.x, dy = to.y - from.y;
  return (Math.atan2(Math.abs(dx), Math.abs(dy)) * 180) / Math.PI;
}

const visible = (p) => p && (p.visibility ?? 1) >= MIN_VISIBILITY;

// Pasa de coordenadas normalizadas (0–1) a proporciones reales de la imagen,
// para que los ángulos no se deformen en videos verticales.
function toPixels(landmarks, aspect) {
  return landmarks.map((p) => ({ x: p.x * aspect, y: p.y, visibility: p.visibility ?? 1 }));
}

// Elige el lado del cuerpo (izq/der) mejor visto por la cámara.
function pickSide(lm, ids) {
  const score = (side) => ids[side].reduce((s, i) => s + (lm[i]?.visibility ?? 0), 0);
  const side = score('L') >= score('R') ? 'L' : 'R';
  const pts = ids[side].map((i) => lm[i]);
  return pts.every(visible) ? pts : null;
}

// Suavizado exponencial para quitar el temblor de la detección.
function smoother(alpha = 0.4) {
  let v = null;
  return (x) => (Number.isNaN(x) ? v : (v = v == null ? x : v + alpha * (x - v)));
}

// ---------- Definición de ejercicios ----------
// Cada ejercicio define:
//   measure(lm)   → métricas del fotograma (o null si no se ve bien el cuerpo)
//   driver        → métrica que marca la repetición (baja al bajar)
//   upAt / downAt → umbrales de la máquina de estados (con histéresis)
//   checks        → reglas evaluadas sobre toda la repetición
//   live(m)       → avisos instantáneos durante el movimiento

export const EXERCISES = {
  sentadilla: {
    nombre: 'Sentadilla',
    camara: 'Grábate de lado, con el cuerpo entero en el encuadre.',
    incompleta: 'Termina cada repetición poniéndote completamente de pie.',
    driver: 'rodilla',
    upAt: 160,   // de pie
    downAt: 120, // empezó a bajar de verdad
    measure(lm) {
      const p = pickSide(lm, {
        L: [LM.L_SHOULDER, LM.L_HIP, LM.L_KNEE, LM.L_ANKLE],
        R: [LM.R_SHOULDER, LM.R_HIP, LM.R_KNEE, LM.R_ANKLE],
      });
      if (!p) return null;
      const [hombro, cadera, rodilla, tobillo] = p;
      return {
        rodilla: angle(cadera, rodilla, tobillo),
        torso: leanFromVertical(cadera, hombro),
        // >0 cuando la cadera queda más abajo que la rodilla (y crece hacia abajo)
        caderaBajoRodilla: cadera.y - rodilla.y,
      };
    },
    checks: [
      {
        id: 'profundidad',
        ok: (r) => r.min.rodilla <= 100,
        msg: (r) => `Baja más: llegaste a ${Math.round(r.min.rodilla)}°, apunta a 90° o menos (muslo paralelo al suelo).`,
      },
      {
        id: 'espalda',
        ok: (r) => r.max.torso <= 50,
        msg: (r) => `Mantén el pecho arriba: el torso se inclinó ${Math.round(r.max.torso)}° (máx. recomendado ~50°).`,
      },
    ],
    live(m) {
      if (m.torso > 55) return 'Pecho arriba';
      return null;
    },
  },

  flexion: {
    nombre: 'Flexión de brazos',
    camara: 'Grábate de lado, a la altura del suelo, con todo el cuerpo visible.',
    incompleta: 'Extiende completamente los brazos al subir.',
    driver: 'codo',
    upAt: 150,
    downAt: 120,
    measure(lm) {
      const p = pickSide(lm, {
        L: [LM.L_SHOULDER, LM.L_ELBOW, LM.L_WRIST, LM.L_HIP, LM.L_ANKLE],
        R: [LM.R_SHOULDER, LM.R_ELBOW, LM.R_WRIST, LM.R_HIP, LM.R_ANKLE],
      });
      if (!p) return null;
      const [hombro, codo, muneca, cadera, tobillo] = p;
      // Signo: positivo si la cadera cae por debajo de la línea hombro–tobillo.
      const t = (cadera.x - hombro.x) / ((tobillo.x - hombro.x) || 1e-6);
      const yLinea = hombro.y + t * (tobillo.y - hombro.y);
      return {
        codo: angle(hombro, codo, muneca),
        cuerpo: angle(hombro, cadera, tobillo),
        caderaCaida: cadera.y > yLinea,
      };
    },
    checks: [
      {
        id: 'profundidad',
        ok: (r) => r.min.codo <= 95,
        msg: (r) => `Baja más el pecho: el codo llegó a ${Math.round(r.min.codo)}°, busca 90° o menos.`,
      },
      {
        id: 'cuerpo',
        ok: (r) => r.min.cuerpo >= 160,
        msg: (r) =>
          r.flags.caderaCaida
            ? 'Aprieta abdomen y glúteos: la cadera se te cae.'
            : 'No subas la cadera: mantén el cuerpo como una tabla.',
      },
    ],
    live(m) {
      if (m.cuerpo < 155) return m.caderaCaida ? 'Cadera arriba' : 'Baja la cadera';
      return null;
    },
  },
};

// ---------- Analizador ----------

export function createAnalyzer(exerciseId, { aspect = 1 } = {}) {
  const ex = EXERCISES[exerciseId];
  if (!ex) throw new Error(`Ejercicio desconocido: ${exerciseId}`);

  const smooth = {};
  let phase = 'inicio'; // inicio → arriba → bajando → subiendo → arriba …
  let current = null;   // acumulador de la repetición en curso
  let lastSeen = 0;
  const reps = [];

  const newRep = (t) => ({ start: t, min: {}, max: {}, maxAfter: {}, flags: {}, reachedBottom: false });

  function track(rep, m, afterBottom) {
    for (const [k, v] of Object.entries(m)) {
      if (typeof v === 'boolean') continue; // las banderas se guardan aparte (flags)
      rep.min[k] = Math.min(rep.min[k] ?? Infinity, v);
      rep.max[k] = Math.max(rep.max[k] ?? -Infinity, v);
      if (afterBottom) rep.maxAfter[k] = Math.max(rep.maxAfter[k] ?? -Infinity, v);
    }
  }

  function finishRep(t, completa) {
    const problems = ex.checks.filter((c) => !c.ok(current)).map((c) => ({ id: c.id, msg: c.msg(current) }));
    if (!completa) problems.push({ id: 'incompleta', msg: ex.incompleta });
    const rep = {
      n: reps.length + 1,
      ok: problems.length === 0,
      problems,
      durationMs: t - current.start,
      min: current.min,
      max: current.max,
    };
    reps.push(rep);
    current = null;
    return rep;
  }

  return {
    exercise: ex,

    /**
     * @param landmarks 33 puntos normalizados de MediaPipe (o null si no hay persona)
     * @param tMs tiempo del fotograma en ms
     */
    update(landmarks, tMs) {
      const out = { reps: reps.length, phase, cue: null, rep: null, visible: false, metrics: null };
      if (!landmarks) {
        out.cue = tMs - lastSeen > 1000 ? 'No te veo: ponte frente a la cámara' : null;
        return out;
      }
      const raw = ex.measure(toPixels(landmarks, aspect));
      if (!raw) {
        out.cue = 'Asegúrate de que se vea todo tu cuerpo';
        return out;
      }
      lastSeen = tMs;
      out.visible = true;

      const m = {};
      for (const [k, v] of Object.entries(raw)) {
        if (typeof v === 'boolean') { m[k] = v; continue; }
        smooth[k] ??= smoother();
        m[k] = smooth[k](v);
      }
      out.metrics = m;
      const d = m[ex.driver];

      switch (phase) {
        case 'inicio':
          if (d >= ex.upAt) phase = 'arriba';
          else out.cue = 'Ponte en la posición inicial';
          break;
        case 'arriba':
          if (d < ex.upAt - 10) { phase = 'bajando'; current = newRep(tMs); }
          break;
        case 'bajando':
          track(current, m, false);
          if (m.caderaCaida !== undefined && m.cuerpo === current.min.cuerpo) current.flags.caderaCaida = m.caderaCaida;
          if (d <= ex.downAt) current.reachedBottom = true;
          // Detecta el punto más bajo: el ángulo empieza a subir
          if (current.reachedBottom && d > current.min[ex.driver] + 8) phase = 'subiendo';
          // Volvió arriba sin llegar a bajar lo suficiente: no cuenta (amago)
          if (!current.reachedBottom && d >= ex.upAt) { phase = 'arriba'; current = null; }
          break;
        case 'subiendo':
          track(current, m, true);
          if (m.caderaCaida !== undefined && m.cuerpo === current.min.cuerpo) current.flags.caderaCaida = m.caderaCaida;
          if (d >= ex.upAt) { out.rep = finishRep(tMs, true); phase = 'arriba'; }
          // Volvió a bajar sin terminar de subir: se cuenta como una repetición incompleta
          else if (d < current.min[ex.driver] + 3 && current.maxAfter[ex.driver] - d > 20) {
            out.rep = finishRep(tMs, false);
            phase = 'bajando';
            current = newRep(tMs);
          }
          break;
      }

      out.phase = phase;
      out.reps = reps.length;
      out.cue = out.cue ?? ex.live?.(m) ?? null;
      return out;
    },

    summary() {
      const total = reps.length;
      const buenas = reps.filter((r) => r.ok).length;
      const conteo = {};
      for (const r of reps) for (const p of r.problems) {
        conteo[p.id] ??= { veces: 0, ejemplo: p.msg };
        conteo[p.id].veces++;
      }
      const errores = Object.entries(conteo)
        .sort((a, b) => b[1].veces - a[1].veces)
        .map(([id, v]) => ({ id, veces: v.veces, consejo: v.ejemplo }));
      return {
        ejercicio: ex.nombre,
        total,
        buenas,
        porcentaje: total ? Math.round((buenas / total) * 100) : 0,
        errores,
        reps,
      };
    },
  };
}
