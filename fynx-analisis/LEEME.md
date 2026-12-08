# FYNX · Analiza tu técnica

Pantalla que analiza un ejercicio con la cámara del teléfono (en vivo) o con un
video subido. Detecta el cuerpo con **MediaPipe Pose**, cuenta repeticiones y dice
si cada una está bien hecha y qué corregir, en pantalla y por voz.

Todo corre en el teléfono: los videos **no se suben a ningún servidor**.

## Archivos

| Archivo | Qué hace |
|---|---|
| `analisis-ejercicio.html` | La pantalla (3 pasos: elegir → analizar → resultado) |
| `analisis-ejercicio.css` | Estilos (cambia las variables `--ae-*` por la paleta FYNX) |
| `analisis-ejercicio.js` | Conecta cámara/video + MediaPipe + analizador |
| `exercise-analyzer.js` | Lógica pura: ángulos, conteo de reps, reglas de técnica |
| `test/` | Pruebas: `node --test test/exercise-analyzer.test.mjs` |

## Cómo integrarlo en FYNX

1. Copia los 4 archivos (`.html`, `.css`, `.js` ×2) a `src/public/`.
2. Agrega un botón en `cliente.html`, por ejemplo:
   ```html
   <a class="..." href="analisis-ejercicio.html">Analiza tu técnica</a>
   ```
3. Despliega en Vercel como siempre. La cámara solo funciona en **HTTPS**
   (Vercel ya lo es) o en `localhost`.
4. En la app de Android (TWA) la cámara funciona igual que en Chrome; la primera
   vez el teléfono pedirá permiso.

### Guardar el resultado en el historial del cliente (opcional)

Al terminar, la pantalla emite un evento con el resumen:

```js
window.addEventListener('fynx:analisis', (e) => {
  // e.detail = { ejercicio, ejercicioId, total, buenas, porcentaje, errores, reps, fecha }
  fetch('/api/analisis', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(e.detail) });
});
```

### Servir MediaPipe desde FYNX en vez del CDN (opcional)

Por defecto se descarga de jsDelivr y Google (~6 MB el modelo, se guarda en caché).
Para no depender de terceros:

```bash
npm i @mediapipe/tasks-vision
mkdir -p src/public/vendor/mediapipe
cp -r node_modules/@mediapipe/tasks-vision/{vision_bundle.mjs,wasm} src/public/vendor/mediapipe/
curl -L -o src/public/vendor/mediapipe/pose_landmarker_lite.task \
  https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task
```

y en `analisis-ejercicio.html` define `window.FYNX_MEDIAPIPE` (ya está el ejemplo comentado).

## Ejercicios y reglas actuales

**Sentadilla** (grabar de lado)
- Profundidad: rodilla a ≤ 100° (muslo paralelo).
- Espalda: torso inclinado ≤ 50° respecto a la vertical.
- Repetición completa: terminar de pie (≥ 160°).

**Flexión de brazos** (grabar de lado, cámara a ras de suelo)
- Profundidad: codo a ≤ 95°.
- Cuerpo recto: hombro–cadera–tobillo ≥ 160° (distingue cadera caída / levantada).
- Repetición completa: brazos extendidos (≥ 150°).

Un "amago" (bajar poco y volver) no cuenta como repetición.

## Agregar un ejercicio nuevo

En `exercise-analyzer.js`, dentro de `EXERCISES`, agrega una entrada con:
`measure(lm)` (los ángulos a medir), `driver` (el ángulo que marca la
repetición), `upAt`/`downAt` (umbrales), `checks` (reglas con su mensaje) e
`incompleta`. Copia `sentadilla` como plantilla y añade una prueba en `test/`.

Candidatos siguientes: zancada, peso muerto, plancha (por tiempo), press militar, curl de bíceps.

> Los umbrales son valores de referencia. Conviene que un entrenador FYNX los
> revise y ajuste según el nivel de cada cliente antes de lanzarlo.
