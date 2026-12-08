# FYNX · Voz de Catalina para el reel de técnica (remo).
# Misma voz que los reels anteriores: es-CL-CatalinaNeural, rate +4 %.
#
# Uso (en C:\Users\FYNX\Documents\fynx-herramientas, con el reel al lado):
#   venv_voz\Scripts\python.exe voz_reel_tecnica.py fynx-reel-tecnica-remo.mp4
# Resultado: fynx-reel-tecnica-remo-voz.mp4
#
# A Microsoft solo se envía el texto del guion.
import asyncio, os, subprocess, sys
import edge_tts

VOZ, RATE = "es-CL-CatalinaNeural", "+4%"
# La marca se pronuncia "Fainex". La voz recibe esta escritura; el texto en pantalla sigue diciendo FYNX.
PRONUNCIACION = {"FYNX": "Fainex", "Fynx": "Fainex", "fynx": "Fainex"}

def para_voz(texto):
    for marca, dicho in PRONUNCIACION.items():
        texto = texto.replace(marca, dicho)
    return texto
# (segundo en que empieza, texto). Calzan con las escenas del reel.
GUION = [
    (0.3, "¿Haces bien tus ejercicios? La app FYNX te lo dice."),
    (4.2, "Te grabas con el celular, y la app cuenta cada repetición y te corrige en vivo."),
    (10.3, "Siete de siete, bien hechas."),
    (13.9, "Te da tu resultado, y si algo falla, cómo mejorarlo."),
    (17.9, "Se adapta a tu cuerpo, tu nivel y tus molestias."),
    (21.4, "Doce ejercicios, basados en estudios."),
    (24.8, "Analiza tu técnica en la app FYNX."),
]

def ffmpeg():
    if os.environ.get("FFMPEG"): return os.environ["FFMPEG"]
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"

FF = ffmpeg()
run = lambda *a: subprocess.run([FF, "-v", "error", "-y", *a], check=True)

def duracion(path):
    out = subprocess.run([FF, "-i", path], capture_output=True, text=True).stderr
    h, m, s = out.split("Duration: ")[1].split(",")[0].split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)

async def main(reel):
    os.makedirs("voz_catalina", exist_ok=True)
    partes, fin_anterior = [], 0.0
    for i, (t, texto) in enumerate(GUION):
        mp3, wav = f"voz_catalina/tecnica_{i}.mp3", f"voz_catalina/tecnica_{i}.wav"
        await edge_tts.Communicate(para_voz(texto), VOZ, rate=RATE, proxy=os.environ.get("HTTPS_PROXY")).save(mp3)
        run("-i", mp3, "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse", "-ar", "48000", "-ac", "1", wav)
        d = duracion(wav)
        inicio = max(t, fin_anterior + 0.15)  # nunca se pisan dos frases
        if inicio > t + 0.01: print(f"Aviso: la frase {i + 1} se corrió {inicio - t:.1f} s para no pisar la anterior")
        partes.append((inicio, wav)); fin_anterior = inicio + d
        print(f"{i + 1}. {inicio:5.1f}–{fin_anterior:5.1f} s  {texto}")
    if fin_anterior > duracion(reel): print("Aviso: la última frase termina después del video")

    args, filtros = ["-i", reel], []
    for k, (inicio, wav) in enumerate(partes):
        args += ["-i", wav]
        filtros.append(f"[{k + 1}:a]adelay={int(inicio * 1000)}:all=1[v{k}]")
    voces = "".join(f"[v{k}]" for k in range(len(partes)))
    filtros.append(f"{voces}amix=inputs={len(partes)}:normalize=0,volume=1.6,asplit=2[voz][llave]")
    # La música baja sola cuando habla Catalina
    filtros.append("[0:a]volume=0.55[mus];[mus][llave]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350[musb]")
    filtros.append("[musb][voz]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    salida = os.path.splitext(reel)[0] + "-voz.mp4"
    run(*args, "-filter_complex", ";".join(filtros), "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", salida)
    print("Listo:", salida)

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "fynx-reel-tecnica-remo.mp4"))
