import discord
from discord import app_commands
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont
import io
import json
import requests
import os
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path


def app_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def data_dir():
    configured = os.environ.get("DATA_DIR", "").strip()
    base = Path(configured) if configured else app_dir()
    base.mkdir(parents=True, exist_ok=True)
    return base


def data_file(name):
    target = data_dir() / name
    bundled = app_dir() / name
    if not target.exists() and bundled.exists() and target.resolve() != bundled.resolve():
        target.write_bytes(bundled.read_bytes())
    return target


def resource_path(relative_path):
    externo = app_dir() / relative_path
    if externo.exists():
        return externo
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative_path


def cargar_env():
    env_path = app_dir() / ".env"
    token_path = app_dir() / "TOKEN.txt"

    if token_path.exists() and "DISCORD_TOKEN" not in os.environ:
        token = token_path.read_text(encoding="utf-8").strip()
        if token and not token.startswith("pega_"):
            os.environ["DISCORD_TOKEN"] = token

    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


cargar_env()

intents = discord.Intents.default()
intents.members = True  # Necesario para roles

bot = commands.Bot(command_prefix='/', intents=intents)
DUELOS_FILE = data_file("duelos.json")
SALON_FILE = data_file("salon_reyes.json")
DUELOS_REY_CHANNEL_ID = 1397849409718583378

rol_a_insignia = {
    "Rey de los Achillobator": "insignias/rey_de_los_achillobator.png",
    "Rey de los Albertaceratops": "insignias/rey_de_los_albertaceratops.png",
    "Rey de los Alioramus": "insignias/rey_de_los_alioramus.png",
    "Rey de los Allosaurus": "insignias/rey_de_los_allosaurus.png",
    "Rey de los Amargasaurus": "insignias/rey_de_los_amargasaurus.png",
    "Rey de los Anodontosaurus": "insignias/rey_de_los_anodontosaurus.png",
    "Rey de los Barsboldia": "insignias/rey_de_los_barsboldia.png",
    "Rey de los Camptosaurus": "insignias/rey_de_los_camptosaurus.png",
    "Rey de los Ceratosaurus": "insignias/rey_de_los_ceratosaurus.png",
    "Rey de los Concavenator": "insignias/rey_de_los_concavenator.png",
    "Rey de los Daspletosaurus": "insignias/rey_de_los_daspletosaurus.png",
    "Rey de los Deinocheirus": "insignias/rey_de_los_deinocheirus.png",
    "Rey de los Deinonychus": "insignias/rey_de_los_deinonychus.png",
    "Rey de los Eotriceratops": "insignias/rey_de_los_eotriceratops.png",
    "Rey de los Eurhinosaurus": "insignias/rey_de_los_eurhinosaurus.png",
    "Rey de los Hatz": "insignias/rey_de_los_hatz.png",
    "Rey de los Iguanodon": "insignias/rey_de_los_iguanodon.png",
    "Rey de los Kaiwhekea": "insignias/rey_de_los_kaiwhekea.png",
    "Rey de los Kentrosaurus": "insignias/rey_de_los_kentrosaurus.png",
    "Rey de los Lambeosaurus": "insignias/rey_de_los_lambeosaurus.png",
    "Rey de los Latenivenatrix": "insignias/rey_de_los_latenivenatrix.png",
    "Rey de las Megas": "insignias/rey_de_los_megalania.png",
    "Rey de los Metriacanthosaurus": "insignias/rey_de_los_metriacanthosaurus.png",
    "Rey de los Miragaia": "insignias/rey_de_los_miragaia.png",
    "Rey de los Pachys": "insignias/rey_de_los_pachys.png",
    "Rey de los Pycnos": "insignias/rey_de_los_pycno.png",
    "Rey de los Rhamphorhynchus": "insignias/rey_de_los_rhamphorhynchus.png",
    "Rey de los Sarcosuchus": "insignias/rey_de_los_sarcosuchus.png",
    "Rey de los Spinosaurus": "insignias/rey_de_los_spinosaurus.png",
    "Rey de los Stegosaurus": "insignias/rey_de_los_stegosaurus.png",
    "Rey de los Struthiomimus": "insignias/rey_de_los_struthiomimus.png",
    "Rey de los Styracosaurus": "insignias/rey_de_los_styracosaurus.png",
    "Rey de los Suchomimus": "insignias/rey_de_los_suchomimus.png",
    "Rey de los Thalassodromeus": "insignias/rey_de_los_thalassodromeus.png",
    "Rey de los Rexes": "insignias/rey_de_los_tyrannosaurus.png",
    "Rey de los Tyrannotitan": "insignias/rey_de_los_tyrannotitan.png",
    "EXT Soldado": "insignias/soldadoext.png",
    "líderes": "insignias/lideres.png",
    "Líderes Fundadores": "insignias/liderfundador.png",
    "Mini líder xaico": "insignias/minilider.png",
    "EXT Boosters": "insignias/extbooster.png"
}

rol_a_insignia.update({
    "Rey de los Amargasaurus": "insignias/rey_de_los_amarga.png",
    "Rey de los Daspletosaurus": "insignias/rey_de_los_daspleto.png",
    "Rey de los Sarcosuchus": "insignias/rey_de_los_sucho.png",
    "Rey de los Suchomimus": "insignias/rey_de_los_sucho.png",
    "Rey de los Spinosaurus": "insignias/rey_de_los_espinosaurus.png",
    "Rey de los Rexes": "insignias/rey_de_los_rex.png",
    "Rey de los Tyrannosaurus": "insignias/rey_de_los_rex.png",
    "Rey de los Rhamphys": "insignias/rey_de_los_hatz.png",
    "Rey de los Rhamphorhynchus": "insignias/rey_de_los_hatz.png",
    "Rey de los Ramphys": "insignias/rey_de_los_ramphys.png",
    "Rey de los Tyrannotitan": "insignias/rey_de_los_rex.png",
    "Rey de los Styras": "insignias/rey_de_los_styras.png",
    "Rey de los Styracosaurus": "insignias/rey_de_los_styras.png",
    "Rey de los Stegos": "insignias/rey_de_los_stegosaurus.png",
    "Rey de los Stegosaurus": "insignias/rey_de_los_stegosaurus.png",
    "Rey de los Struthis": "insignias/rey_de_los_struthiumimus.png",
    "Rey de los Struthiomimus": "insignias/rey_de_los_struthiumimus.png",
    "lideres": "insignias/lideres.png",
    "líderes": "insignias/lideres.png",
    "Lideres": "insignias/lideres.png",
    "Líderes": "insignias/lideres.png",
    "Lideres Fundadores": "insignias/liderfundador.png",
    "Líderes Fundadores": "insignias/liderfundador.png",
    "Mini lider xaico": "insignias/minilider.png",
    "Mini líder xaico": "insignias/minilider.png",
})

def limpiar_nombre_rol(nombre):
    nombre = re.sub(r'<a?:.+?:\d+>', '', nombre)
    nombre = re.sub(r':[a-zA-Z0-9_]+:', '', nombre)
    nombre = re.sub(r'[\U0001F300-\U0001FAFF\u200d\u2640-\u2642]', '', nombre)
    nombre = nombre.strip()
    return nombre


def normalizar_texto(texto):
    texto = limpiar_nombre_rol(texto).lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^a-z0-9]+", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


rol_normalizado_a_insignia = {
    normalizar_texto(nombre): insignia for nombre, insignia in rol_a_insignia.items()
}


def insignia_para_rol(nombre_rol):
    normalizado = normalizar_texto(nombre_rol)
    if normalizado in rol_normalizado_a_insignia:
        insignia = rol_normalizado_a_insignia[normalizado]
        if resource_path(insignia).exists():
            return insignia

    for rol_base, insignia in rol_normalizado_a_insignia.items():
        if rol_base and (rol_base in normalizado or normalizado in rol_base) and resource_path(insignia).exists():
            return insignia

    if "allo" in normalizado:
        return "insignias/rey_de_los_allosaurus.png"
    if "amarga" in normalizado:
        return "insignias/rey_de_los_amarga.png"
    if "daspleto" in normalizado:
        return "insignias/rey_de_los_daspleto.png"
    if "eotriceratops" in normalizado:
        return "insignias/rey_de_los_eotriceratops.png"
    if "ramphy" in normalizado or "rhamphy" in normalizado or "rhamphorhynchus" in normalizado:
        if resource_path("insignias/rey_de_los_ramphys.png").exists():
            return "insignias/rey_de_los_ramphys.png"
        return "insignias/rey_de_los_hatz.png"
    if "hatz" in normalizado:
        return "insignias/rey_de_los_hatz.png"
    if "kaiwhekea" in normalizado:
        return "insignias/rey_de_los_kaiwhekea.png"
    if "mega" in normalizado or "megalania" in normalizado:
        return "insignias/rey_de_los_megalania.png"
    if "pachy" in normalizado:
        return "insignias/rey_de_los_pachys.png"
    if "pycno" in normalizado:
        return "insignias/rey_de_los_pycno.png"
    if "rex" in normalizado or "tyranno" in normalizado or "tyrannotitan" in normalizado:
        return "insignias/rey_de_los_rex.png"
    if "sarco" in normalizado or "sucho" in normalizado:
        return "insignias/rey_de_los_sucho.png"
    if "spino" in normalizado:
        return "insignias/rey_de_los_espinosaurus.png"
    if "styra" in normalizado or "styraco" in normalizado:
        return "insignias/rey_de_los_styras.png"
    if "stego" in normalizado or "stegosaurus" in normalizado:
        return "insignias/rey_de_los_stegosaurus.png"
    if "struth" in normalizado:
        if resource_path("insignias/rey_de_los_struthiumimus.png").exists():
            return "insignias/rey_de_los_struthiumimus.png"
        return "insignias/rey_de_los_struthiomimus.png"
    if "kentro" in normalizado:
        return None
    if "soldado" in normalizado:
        return "insignias/soldadoext.png"
    if "fundador" in normalizado:
        return "insignias/liderfundador.png"
    if "mini" in normalizado and "lider" in normalizado:
        return "insignias/minilider.png"
    if "lider" in normalizado:
        return "insignias/lideres.png"
    if "booster" in normalizado or "boost" in normalizado:
        return "insignias/extbooster.png"
    return None


def es_rol_medalla(nombre_rol):
    normalizado = normalizar_texto(nombre_rol)
    return (
        insignia_para_rol(nombre_rol) is not None
        or "rey de" in normalizado
        or "lider" in normalizado
        or "soldado" in normalizado
        or "booster" in normalizado
        or "boost" in normalizado
    )


def es_corona(nombre_rol):
    return "rey de" in normalizar_texto(nombre_rol)


def nombre_dino_desde_corona(nombre_rol):
    nombre = limpiar_nombre_rol(nombre_rol)
    nombre = re.sub(r"(?i)^rey\s+de\s+(los|las|el|la)\s+", "", nombre).strip()
    nombre = re.sub(r"(?i)^rey\s+de\s+", "", nombre).strip()
    return nombre or nombre_rol


def ahora_iso():
    return datetime.now(timezone.utc).isoformat()


def cargar_duelos():
    if not DUELOS_FILE.exists():
        return []
    try:
        data = json.loads(DUELOS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception as e:
        print(f"No pude leer duelos.json: {e}")
        return []


def guardar_duelos(duelos):
    DUELOS_FILE.write_text(json.dumps(duelos, ensure_ascii=False, indent=2), encoding="utf-8")


def cargar_salon():
    if not SALON_FILE.exists():
        return {"message_id": None, "channel_id": None, "entries": {}}
    try:
        data = json.loads(SALON_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"message_id": None, "channel_id": None, "entries": {}}
        data.setdefault("message_id", None)
        data.setdefault("channel_id", None)
        data.setdefault("entries", {})
        return data
    except Exception as e:
        print(f"No pude leer salon_reyes.json: {e}")
        return {"message_id": None, "channel_id": None, "entries": {}}


def guardar_salon(data):
    SALON_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def siguiente_duelo_id(duelos):
    usados = [int(duelo.get("id", 0)) for duelo in duelos if str(duelo.get("id", "")).isdigit()]
    return (max(usados) + 1) if usados else 1


def buscar_duelo(duelos, duelo_id):
    for duelo in duelos:
        if int(duelo.get("id", 0)) == int(duelo_id):
            return duelo
    return None


def duelo_activo_por_corona(duelos, guild_id, role_id):
    for duelo in duelos:
        if (
            str(duelo.get("guild_id")) == str(guild_id)
            and str(duelo.get("corona_role_id")) == str(role_id)
            and duelo.get("status") in ("pendiente", "aceptado")
        ):
            return duelo
    return None


def nombre_limpio_mencion(usuario_id):
    return f"<@{usuario_id}>"


class RolVirtual:
    def __init__(self, role_id, nombre=None):
        self.id = int(role_id)
        self.name = nombre or f"Rol {role_id}"


async def obtener_miembro(interaction, usuario=None):
    usuario = usuario or interaction.user
    if isinstance(usuario, discord.Member) and getattr(usuario, "_roles", None):
        return usuario

    if interaction.guild:
        miembro = interaction.guild.get_member(usuario.id)
        if miembro and getattr(miembro, "_roles", None):
            return miembro
        try:
            return await interaction.guild.fetch_member(usuario.id)
        except Exception as e:
            print(f"No pude cargar roles de {usuario}: {e}")
    return usuario


async def roles_visibles(usuario, guild):
    roles = []
    roles_por_id = {}
    if guild:
        roles_por_id.update({role.id: role for role in guild.roles})
        if len(roles_por_id) <= 1:
            try:
                roles_servidor = await guild.fetch_roles()
                roles_por_id.update({role.id: role for role in roles_servidor})
            except Exception as e:
                print(f"No pude consultar roles del servidor: {e}")

    if isinstance(usuario, discord.Member):
        roles = [role for role in usuario.roles if role.name != "@everyone"]

        raw_ids = list(getattr(usuario, "_roles", []) or [])
        for role_id in raw_ids:
            role = roles_por_id.get(int(role_id))
            if role and role.name != "@everyone" and role not in roles:
                roles.append(role)
            elif not role:
                roles.append(RolVirtual(role_id))

    return sorted(roles, key=lambda r: (0 if es_corona(r.name) else 1, normalizar_texto(r.name)))


async def roles_del_servidor(guild):
    if not guild:
        return []
    roles = [role for role in guild.roles if role.name != "@everyone"]
    if roles:
        return roles
    try:
        roles = await guild.fetch_roles()
        return [role for role in roles if role.name != "@everyone"]
    except Exception as e:
        print(f"No pude consultar roles del servidor para duelos: {e}")
        return []


async def buscar_rol_corona(guild, texto):
    buscado = normalizar_texto(texto)
    if not buscado:
        return None

    roles = [role for role in await roles_del_servidor(guild) if es_corona(role.name)]
    if not roles:
        return None

    candidatos = []
    for role in roles:
        nombre = normalizar_texto(role.name)
        sin_prefijo = nombre.replace("rey de los ", "").replace("rey de las ", "").replace("rey de ", "")
        if buscado == nombre or buscado == sin_prefijo:
            return role
        if buscado in nombre or buscado in sin_prefijo or sin_prefijo in buscado:
            candidatos.append(role)

    return candidatos[0] if len(candidatos) == 1 else None


async def autocompletar_corona_por_estado(interaction: discord.Interaction, actual: str, ocupada=None):
    actual_norm = normalizar_texto(actual or "")
    opciones = []
    vistos = set()

    roles = []
    if interaction.guild:
        roles = [role for role in await roles_del_servidor(interaction.guild) if es_corona(role.name)]

    if roles:
        for role in sorted(roles, key=lambda r: normalizar_texto(nombre_dino_desde_corona(r.name))):
            duenios = await miembros_con_rol(interaction.guild, role)
            esta_ocupada = bool(duenios)
            if ocupada is not None and esta_ocupada != ocupada:
                continue
            dino = nombre_dino_desde_corona(role.name)
            texto_busqueda = normalizar_texto(f"{dino} {role.name}")
            if actual_norm and actual_norm not in texto_busqueda:
                continue
            nombre = f"{dino} - {'ocupada' if esta_ocupada else 'libre'}"[:100]
            valor = role.name[:100]
            if valor not in vistos:
                opciones.append(app_commands.Choice(name=nombre, value=valor))
                vistos.add(valor)
            if len(opciones) >= 25:
                return opciones

    if ocupada is not False:
        return opciones

    for nombre_rol in sorted(rol_a_insignia.keys(), key=lambda n: normalizar_texto(nombre_dino_desde_corona(n))):
        if not es_corona(nombre_rol):
            continue
        dino = nombre_dino_desde_corona(nombre_rol)
        texto_busqueda = normalizar_texto(f"{dino} {nombre_rol}")
        if actual_norm and actual_norm not in texto_busqueda:
            continue
        valor = nombre_rol[:100]
        if valor not in vistos:
            opciones.append(app_commands.Choice(name=dino[:100], value=valor))
            vistos.add(valor)
        if len(opciones) >= 25:
            break

    return opciones


async def autocompletar_corona_libre(interaction: discord.Interaction, actual: str):
    return await autocompletar_corona_por_estado(interaction, actual, ocupada=False)


async def autocompletar_corona_ocupada(interaction: discord.Interaction, actual: str):
    return await autocompletar_corona_por_estado(interaction, actual, ocupada=True)


async def miembro_tiene_rol(miembro, role, guild):
    roles = await roles_visibles(miembro, guild)
    return any(getattr(r, "id", None) == role.id for r in roles)


async def miembros_con_rol(guild, role):
    if not guild or not role:
        return []

    encontrados = {m.id: m for m in role.members if not m.bot}
    if encontrados:
        return list(encontrados.values())

    for member in guild.members:
        if member.bot:
            continue
        if any(getattr(r, "id", None) == role.id for r in getattr(member, "roles", [])):
            encontrados[member.id] = member

    try:
        async for member in guild.fetch_members(limit=None):
            if member.bot:
                continue
            raw_ids = [int(rid) for rid in list(getattr(member, "_roles", []) or [])]
            if role.id in raw_ids:
                encontrados[member.id] = member
    except Exception as e:
        print(f"No pude consultar miembros para el rol {role.name}: {e}")

    return list(encontrados.values())


def buscar_canal_texto(guild, nombre_normalizado):
    if not guild:
        return None
    for canal in guild.text_channels:
        if normalizar_texto(canal.name) == nombre_normalizado:
            return canal
    return None


def canal_duelos_rey(guild):
    if not guild:
        return None
    canal = guild.get_channel(DUELOS_REY_CHANNEL_ID)
    if canal:
        return canal
    return buscar_canal_texto(guild, "duelos rey")


async def obtener_mensaje_duelo(guild, duelo):
    canal_id = duelo.get("channel_id")
    message_id = duelo.get("message_id")
    if not guild or not canal_id or not message_id:
        return None
    canal = guild.get_channel(int(canal_id))
    if not canal:
        return None
    try:
        return await canal.fetch_message(int(message_id))
    except Exception:
        return None


async def borrar_mensaje_duelo(guild, duelo):
    mensaje = await obtener_mensaje_duelo(guild, duelo)
    if not mensaje:
        return
    try:
        await mensaje.delete()
    except Exception as e:
        print(f"No pude borrar mensaje de duelo {duelo.get('id')}: {e}")


async def editar_mensaje_duelo(guild, duelo, content=None, embed=None, view=None):
    mensaje = await obtener_mensaje_duelo(guild, duelo)
    if not mensaje:
        return False
    try:
        await mensaje.edit(content=content, embed=embed, view=view, allowed_mentions=discord.AllowedMentions(users=True, everyone=False, roles=False))
        return True
    except Exception as e:
        print(f"No pude editar mensaje de duelo {duelo.get('id')}: {e}")
        return False


def fecha_salon(iso_texto=None):
    if not iso_texto:
        return datetime.now(timezone.utc).strftime("%d/%m/%Y")
    try:
        return datetime.fromisoformat(iso_texto).strftime("%d/%m/%Y")
    except Exception:
        return str(iso_texto)[:10]


def es_herbivoro(nombre_dino):
    herbivoros = (
        "amarga", "barsboldia", "eotriceratops", "iguanodon", "kentro",
        "pachy", "stego", "struthio", "styra", "lambeo", "anodonto",
        "miragaia", "campto"
    )
    normalizado = normalizar_texto(nombre_dino)
    return any(nombre in normalizado for nombre in herbivoros)


def nombre_visible_usuario(member):
    return getattr(member, "display_name", str(member)) if member else "Disponible"


async def datos_salon_reyes(guild, salon, duelo=None):
    roles_corona = [role for role in await roles_del_servidor(guild) if es_corona(role.name)]
    roles_corona.sort(key=lambda r: normalizar_texto(nombre_dino_desde_corona(r.name)))
    entries = salon.setdefault("entries", {})
    ahora = ahora_iso()
    datos = []

    for role in roles_corona:
        role_key = str(role.id)
        dino = nombre_dino_desde_corona(role.name)
        duenios = await miembros_con_rol(guild, role)
        rey = duenios[0] if duenios else None
        anterior = entries.get(role_key, {})

        if rey:
            if str(anterior.get("king_id")) == str(rey.id) and anterior.get("since"):
                desde = anterior["since"]
            elif duelo and str(duelo.get("corona_role_id")) == role_key and duelo.get("closed_at"):
                desde = duelo["closed_at"]
            else:
                desde = ahora
            entries[role_key] = {
                "role_name": role.name,
                "dino": dino,
                "king_id": rey.id,
                "king_name": nombre_visible_usuario(rey),
                "since": desde,
            }
        else:
            desde = None
            entries[role_key] = {
                "role_name": role.name,
                "dino": dino,
                "king_id": None,
                "king_name": None,
                "since": None,
            }

        datos.append({
            "role": role,
            "dino": dino,
            "rey": rey,
            "rey_nombre": nombre_visible_usuario(rey) if rey else "Disponible",
            "desde": desde,
            "herbivoro": es_herbivoro(dino),
        })

    return datos


def partir_lineas_salon(lineas, max_chars=3600):
    bloques = []
    actual = ""
    for linea in lineas:
        agregado = linea + "\n"
        if actual and len(actual) + len(agregado) > max_chars:
            bloques.append(actual.strip())
            actual = agregado
        else:
            actual += agregado
    if actual.strip():
        bloques.append(actual.strip())
    return bloques or ["Sin coronas registradas."]


async def construir_embeds_salon(guild, salon, duelo=None):
    datos = await datos_salon_reyes(guild, salon, duelo=duelo)
    lineas_ocupadas = []
    lineas_disponibles = []
    ocupadas = sum(1 for item in datos if item["rey"])

    for item in datos:
        if item["rey"]:
            lineas_ocupadas.append(f"**{item['dino']}**\nRey: {item['rey'].mention}\nDesde: {fecha_salon(item['desde'])}\n")
        else:
            lineas_disponibles.append(f"**{item['dino']}**\nRey: Disponible\nDesde:\n")

    total = len(datos)
    disponibles = total - ocupadas
    embeds = []
    titulo = "Salon de Reyes EXTINCION"
    descripcion = f"Coronas ocupadas: **{ocupadas}** | Disponibles: **{disponibles}** | Total: **{total}**"
    embeds.append(discord.Embed(title=titulo, description=descripcion, color=0xd4af37))

    for idx, bloque in enumerate(partir_lineas_salon(lineas_ocupadas), start=1):
        embeds.append(discord.Embed(title=f"Reyes vigentes {idx}" if idx > 1 else "Reyes vigentes", description=bloque, color=0xd71920))
    for idx, bloque in enumerate(partir_lineas_salon(lineas_disponibles), start=1):
        embeds.append(discord.Embed(title=f"Coronas disponibles {idx}" if idx > 1 else "Coronas disponibles", description=bloque, color=0x23c552))

    embeds[-1].set_footer(text=f"Actualizado: {datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M UTC')}")
    return embeds[:10]


def cargar_fuente(nombre, tam, fallback=None):
    try:
        return ImageFont.truetype(nombre, tam)
    except Exception:
        return fallback or ImageFont.load_default()


def cargar_imagen_cuadrada(path, size):
    img = Image.open(path).convert("RGBA")
    img.thumbnail((size, size), Image.Resampling.LANCZOS)
    lienzo = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    lienzo.paste(img, ((size - img.width) // 2, (size - img.height) // 2), img)
    return lienzo


def dibujar_tarjeta_salon(draw, base_img, escala, x, y, w, h, item, color, font_title, font_text, font_small):
    activo = item["rey"] is not None
    outline = color if activo else (210, 35, 35)
    draw.rounded_rectangle((x, y, x + w, y + h), radius=10, fill=(8, 9, 10, 235), outline=(*outline, 230), width=2)
    draw.rectangle((x + 3, y + 3, x + w - 3, y + h - 3), outline=(*outline, 95), width=1)

    icon_x = x + 16
    icon_y = y + 18
    draw.ellipse((icon_x, icon_y, icon_x + 66, icon_y + 66), fill=(10, 11, 12), outline=(*outline, 230), width=2)
    insignia = insignia_para_rol(item["role"].name)
    insignia_path = resource_path(insignia) if insignia else None
    if insignia_path and insignia_path.exists():
        try:
            icon = cargar_imagen_cuadrada(insignia_path, 58 * escala)
            base_img.paste(icon, ((icon_x + 4) * escala, (icon_y + 4) * escala), icon)
        except Exception:
            insignia_path = None
    if not insignia_path or not insignia_path.exists():
        simbolo = "R" if activo else "C"
        sw, sh = medir_texto(draw, simbolo, font_title)
        draw.text((icon_x + 33 - sw / 2, icon_y + 32 - sh / 2), simbolo, font=font_title, fill=(*outline, 255))

    crown = "Corona disponible"
    dino = recortar_texto(draw, item["dino"].upper(), font_title, w - 104)
    draw.text((x + 94, y + 18), dino, font=font_title, fill=(232, 226, 214))
    if activo:
        rey = recortar_texto(draw, item["rey_nombre"], font_text, w - 112)
        draw.text((x + 94, y + 52), f"Rey: {rey}", font=font_text, fill=(225, 225, 220))
        draw.text((x + 94, y + 80), f"Desde: {fecha_salon(item['desde'])}", font=font_small, fill=(180, 180, 174))
    else:
        draw.text((x + 94, y + 58), crown.upper(), font=font_text, fill=(245, 40, 40))


def generar_imagen_salon(datos):
    escala = 2
    ancho, alto = 1200, 1760
    img = Image.new("RGBA", (ancho * escala, alto * escala), (4, 5, 6, 255))
    draw = ScaledDraw(ImageDraw.Draw(img), escala)

    font_title = cargar_fuente("timesbd.ttf", 82 * escala, cargar_fuente("arialbd.ttf", 82 * escala))
    font_sub = cargar_fuente("times.ttf", 28 * escala, cargar_fuente("arial.ttf", 28 * escala))
    font_section = cargar_fuente("timesbd.ttf", 42 * escala, cargar_fuente("arialbd.ttf", 42 * escala))
    font_card_title = cargar_fuente("timesbd.ttf", 24 * escala, cargar_fuente("arialbd.ttf", 24 * escala))
    font_card = cargar_fuente("arial.ttf", 22 * escala)
    font_card_small = cargar_fuente("arial.ttf", 18 * escala)
    font_footer = cargar_fuente("times.ttf", 24 * escala, cargar_fuente("arial.ttf", 24 * escala))

    for yy in range(alto):
        shade = int(5 + (yy / alto) * 12)
        draw.line((0, yy, ancho, yy), fill=(shade, shade, shade, 255))
    for i in range(0, ancho, 38):
        draw.line((i, 0, i - 280, alto), fill=(28, 0, 0, 35), width=1)

    draw.rectangle((16, 16, ancho - 16, alto - 16), outline=(210, 20, 20, 230), width=3)
    draw.rectangle((30, 30, ancho - 30, alto - 30), outline=(70, 8, 8, 180), width=2)
    draw.line((50, 170, 350, 70), fill=(190, 18, 18, 210), width=4)
    draw.line((850, 70, 1150, 170), fill=(190, 18, 18, 210), width=4)

    logo_path = resource_path("insignias/EXTINCION_LOGO.png")
    if not logo_path.exists():
        logo_path = resource_path("insignias/fondo_medallas.png")
    if logo_path.exists():
        try:
            logo = cargar_imagen_cuadrada(logo_path, 136 * escala)
            img.paste(logo, ((ancho // 2 - 68) * escala, 24 * escala), logo)
        except Exception:
            pass

    title = "SALON DE REYES"
    tw, _ = medir_texto(draw, title, font_title)
    draw.text(((ancho - tw) / 2, 148), title, font=font_title, fill=(232, 226, 214))
    sub = "SOLO LOS MAS FUERTES GOBIERNAN SU ESPECIE"
    sw, _ = medir_texto(draw, sub, font_sub)
    draw.text(((ancho - sw) / 2, 236), sub, font=font_sub, fill=(180, 172, 160))

    carnivoros = [d for d in datos if not d["herbivoro"]]
    herbivoros = [d for d in datos if d["herbivoro"]]

    def seccion(nombre, items, y, color):
        nw, _ = medir_texto(draw, nombre, font_section)
        draw.line((76, y + 30, (ancho - nw) / 2 - 28, y + 30), fill=(*color, 180), width=2)
        draw.line(((ancho + nw) / 2 + 28, y + 30, ancho - 76, y + 30), fill=(*color, 180), width=2)
        draw.text(((ancho - nw) / 2, y), nombre, font=font_section, fill=(*color, 255))
        y += 72
        card_w, card_h = 340, 110
        gap_x, gap_y = 20, 18
        start_x = (ancho - (card_w * 3 + gap_x * 2)) // 2
        for idx, item in enumerate(items):
            col = idx % 3
            row = idx // 3
            dibujar_tarjeta_salon(
                draw,
                img,
                escala,
                start_x + col * (card_w + gap_x),
                y + row * (card_h + gap_y),
                card_w,
                card_h,
                item,
                color,
                font_card_title,
                font_card,
                font_card_small,
            )
        return y + (((len(items) + 2) // 3) * (card_h + gap_y))

    y_after = seccion("CARNIVOROS", carnivoros, 300, (225, 30, 30))
    y_after = seccion("HERBIVOROS", herbivoros, min(y_after + 42, 1060), (90, 190, 20))

    footer_y = alto - 130
    draw.rounded_rectangle((70, footer_y, ancho - 70, footer_y + 78), radius=10, fill=(10, 9, 8, 230), outline=(190, 120, 20, 220), width=2)
    footer = "REY ACTIVO: gobierna su especie   |   CORONA DISPONIBLE: trono esperando campeon   |   SOLO LOS FUERTES SOBREVIVEN"
    fw, _ = medir_texto(draw, footer, font_footer)
    draw.text(((ancho - fw) / 2, footer_y + 24), footer, font=font_footer, fill=(226, 184, 74))

    out = io.BytesIO()
    img.save(out, "PNG", optimize=True)
    out.seek(0)
    return out


async def actualizar_salon_reyes(guild, duelo=None, crear_si_falta=True, canal_forzado=None):
    salon = cargar_salon()
    canal = canal_forzado
    if salon.get("channel_id"):
        canal = canal or guild.get_channel(int(salon["channel_id"]))
    if not canal:
        canal = buscar_canal_texto(guild, "salon de reyes")
    if not canal:
        raise ValueError("No encontre el canal #salon-de-reyes.")

    embeds = await construir_embeds_salon(guild, salon, duelo=duelo)
    datos = await datos_salon_reyes(guild, salon, duelo=duelo)
    imagen = generar_imagen_salon(datos)
    file = discord.File(imagen, filename="salon_reyes.png")
    if embeds:
        embeds[0].set_image(url="attachment://salon_reyes.png")
    mensaje = None
    if salon.get("message_id"):
        try:
            mensaje = await canal.fetch_message(int(salon["message_id"]))
        except Exception:
            mensaje = None

    if mensaje:
        await mensaje.edit(content="Lista Oficial de Reyes EXT", embeds=embeds, attachments=[file], allowed_mentions=discord.AllowedMentions.none())
    elif crear_si_falta:
        mensaje = await canal.send("Lista Oficial de Reyes EXT", embeds=embeds, file=file, allowed_mentions=discord.AllowedMentions.none())
    else:
        raise ValueError("No hay mensaje oficial del salon creado.")

    salon["channel_id"] = canal.id
    salon["message_id"] = mensaje.id
    salon["updated_at"] = ahora_iso()
    guardar_salon(salon)
    return mensaje


async def es_lider_clan(miembro, guild):
    roles = await roles_visibles(miembro, guild)
    nombres = [normalizar_texto(role.name) for role in roles]
    return any(nombre in ("lideres", "lideres fundadores") for nombre in nombres)


def describir_estado_duelo(status):
    return {
        "pendiente": "Pendiente de aceptacion",
        "aceptado": "Duelo aceptado",
        "rechazado": "Duelo rechazado",
        "cancelado": "Duelo cancelado",
        "finalizado": "Duelo finalizado",
    }.get(status, status)


def crear_embed_duelo(duelo):
    color = 0xd71920
    if duelo.get("status") == "aceptado":
        color = 0x23c552
    elif duelo.get("status") in ("rechazado", "cancelado"):
        color = 0x7a7f87
    elif duelo.get("status") == "finalizado":
        color = 0xf5c542

    dino = duelo.get("dino_nombre") or nombre_dino_desde_corona(duelo.get("corona_nombre", "corona"))
    embed = discord.Embed(
        title=f"Duelo por la corona de {dino}",
        description=(
            f"Retador: {nombre_limpio_mencion(duelo['retador_id'])}\n"
            f"Rival: {nombre_limpio_mencion(duelo['rival_id'])}\n"
            f"Estado: **{describir_estado_duelo(duelo.get('status'))}**"
        ),
        color=color,
    )
    embed.add_field(name="Dino", value=dino, inline=True)
    embed.add_field(name="Corona", value=duelo.get("corona_nombre", "Corona"), inline=True)
    if duelo.get("motivo"):
        embed.add_field(name="Tipo", value=duelo["motivo"], inline=False)
    if duelo.get("winner_id"):
        embed.add_field(name="Ganador", value=nombre_limpio_mencion(duelo["winner_id"]), inline=False)
    embed.set_footer(text=f"ID del duelo: {duelo.get('id')}")
    return embed


def texto_anuncio_ganador(duelo, ganador, perdedor=None, abdicacion=False):
    dino = duelo.get("dino_nombre") or nombre_dino_desde_corona(duelo.get("corona_nombre", "corona"))
    ganador_m = ganador.mention
    perdedor_m = perdedor.mention if perdedor else nombre_limpio_mencion(duelo.get("rival_id"))

    if abdicacion:
        return (
            f"@everyone ante el llamado por la corona de **{dino}**, {perdedor_m} decidio abdicar su trono. "
            f"Sin derramar sangre, {ganador_m} se alza como nuevo y legitimo soberano de **{dino}**."
        )

    plantillas = [
        (
            f"@everyone en un enfrentamiento salvaje por la corona de **{dino}**, {ganador_m} desato toda su furia. "
            f"{perdedor_m} planto batalla con valor y resistio hasta el final, pero finalmente cayo ante el dominio del depredador supremo. "
            f"{ganador_m} es el nuevo y legitimo rey de **{dino}**."
        ),
        (
            f"@everyone en una batalla despiadada por la corona de **{dino}**, {ganador_m} hizo temblar la tierra. "
            f"{perdedor_m} se enfrento con determinacion, pero no pudo contener el avance del coloso. "
            f"El nuevo soberano de **{dino}** es {ganador_m}."
        ),
        (
            f"@everyone {ganador_m} y {perdedor_m} se batieron en combate por la corona de **{dino}**. "
            f"La lucha fue brutal, pero solo uno podia reclamar el trono. "
            f"{ganador_m} emerge victorioso y porta ahora la corona de **{dino}**."
        ),
    ]
    return plantillas[int(duelo.get("id", 0)) % len(plantillas)]


async def anunciar_resultado_duelo(interaction, duelo, ganador, abdicacion=False):
    perdedor_id = int(duelo["rival_id"]) if ganador.id == int(duelo["retador_id"]) else int(duelo["retador_id"])
    perdedor = interaction.guild.get_member(perdedor_id) if interaction.guild else None
    if not perdedor and interaction.guild:
        try:
            perdedor = await interaction.guild.fetch_member(perdedor_id)
        except Exception:
            perdedor = None

    mensaje = texto_anuncio_ganador(duelo, ganador, perdedor, abdicacion=abdicacion)
    allowed = discord.AllowedMentions(everyone=True, users=True, roles=False)
    canal_anuncios = None
    if interaction.guild:
        for canal in interaction.guild.text_channels:
            if normalizar_texto(canal.name) == "duelos rey":
                canal_anuncios = canal
                break
    if not canal_anuncios:
        canal_anuncios = canal_duelos_rey(interaction.guild)
    if not canal_anuncios:
        raise ValueError("No encontre el canal #duelos-rey para publicar el anuncio.")
    await canal_anuncios.send(mensaje, allowed_mentions=allowed)


async def asignar_corona_duelo(guild, duelo, ganador, reason):
    role = guild.get_role(int(duelo.get("corona_role_id")))
    if not role:
        role = await buscar_rol_corona(guild, duelo.get("corona_nombre", ""))
    if not role:
        raise ValueError("No encontre el rol de esa corona en el servidor.")

    for duenio in await miembros_con_rol(guild, role):
        if duenio.id != ganador.id:
            await duenio.remove_roles(role, reason=reason)
    if not await miembro_tiene_rol(ganador, role, guild):
        await ganador.add_roles(role, reason=reason)
    return role


class DueloView(discord.ui.View):
    def __init__(self, duelo_id):
        super().__init__(timeout=None)
        self.duelo_id = int(duelo_id)
        duelo = buscar_duelo(cargar_duelos(), self.duelo_id)
        if duelo and duelo.get("tipo") == "corona_libre":
            for item in list(self.children):
                if getattr(item, "label", "") == "Abdicar corona":
                    self.remove_item(item)

    async def _responder(self, interaction, nuevo_estado):
        duelos = cargar_duelos()
        duelo = buscar_duelo(duelos, self.duelo_id)
        if not duelo:
            await interaction.response.send_message("No encontre ese duelo guardado.", ephemeral=True)
            return
        if duelo.get("status") != "pendiente":
            await interaction.response.send_message("Ese duelo ya no esta pendiente.", ephemeral=True)
            return
        if interaction.user.id != int(duelo.get("rival_id")):
            await interaction.response.send_message("Solo el rival del duelo puede responder esto.", ephemeral=True)
            return

        duelo["status"] = nuevo_estado
        duelo["accepted_at" if nuevo_estado == "aceptado" else "closed_at"] = ahora_iso()
        guardar_duelos(duelos)

        texto = "Duelo aceptado. Ahora un lider debe usar /ganador cuando terminen." if nuevo_estado == "aceptado" else "Duelo cerrado."
        await interaction.response.edit_message(content=texto, embed=crear_embed_duelo(duelo), view=None)

    @discord.ui.button(label="Aceptar duelo", style=discord.ButtonStyle.success, custom_id="extincion_duelo_aceptar")
    async def aceptar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._responder(interaction, "aceptado")

    @discord.ui.button(label="Abdicar corona", style=discord.ButtonStyle.danger, custom_id="extincion_duelo_abdicar")
    async def ceder(self, interaction: discord.Interaction, button: discord.ui.Button):
        duelos = cargar_duelos()
        duelo = buscar_duelo(duelos, self.duelo_id)
        if not duelo:
            await interaction.response.send_message("No encontre ese duelo guardado.", ephemeral=True)
            return
        if duelo.get("status") != "pendiente":
            await interaction.response.send_message("Ese duelo ya no esta pendiente.", ephemeral=True)
            return
        if interaction.user.id != int(duelo.get("rival_id")):
            await interaction.response.send_message("Solo el rey regente puede abdicar esa corona.", ephemeral=True)
            return
        if not interaction.guild:
            await interaction.response.send_message("Esto solo funciona dentro del servidor.", ephemeral=True)
            return

        role = interaction.guild.get_role(int(duelo.get("corona_role_id")))
        if not role:
            role = await buscar_rol_corona(interaction.guild, duelo.get("corona_nombre", ""))
        rival = await obtener_miembro(interaction, interaction.user)
        if not role or not await miembro_tiene_rol(rival, role, interaction.guild):
            await interaction.response.send_message("Solo el rey regente puede abdicar esa corona.", ephemeral=True)
            return

        ganador = interaction.guild.get_member(int(duelo["retador_id"]))
        if not ganador:
            ganador = await interaction.guild.fetch_member(int(duelo["retador_id"]))

        try:
            await asignar_corona_duelo(interaction.guild, duelo, ganador, f"Corona cedida en duelo #{duelo['id']}")
        except discord.Forbidden:
            await interaction.response.send_message(
                "No pude mover la corona. Dale al bot permiso `Gestionar roles` y pon el rol del bot por encima de las coronas.",
                ephemeral=True,
            )
            return
        except Exception as e:
            await interaction.response.send_message(f"No pude ceder la corona: {e}", ephemeral=True)
            return

        duelo["status"] = "finalizado"
        duelo["winner_id"] = ganador.id
        duelo["closed_at"] = ahora_iso()
        duelo["cedida"] = True
        guardar_duelos(duelos)
        await borrar_mensaje_duelo(interaction.guild, duelo)
        try:
            await actualizar_salon_reyes(interaction.guild, duelo=duelo)
        except Exception as e:
            print(f"No pude actualizar salon de reyes: {e}")
        aviso = ""
        try:
            await anunciar_resultado_duelo(interaction, duelo, ganador, abdicacion=True)
        except Exception as e:
            aviso = f"\nNo pude publicar en #duelos-rey: {e}"
        await interaction.response.send_message(f"Corona abdicada a favor de {ganador.mention}.{aviso}", ephemeral=True)


def medir_texto(draw, texto, font):
    try:
        bbox = draw.textbbox((0, 0), texto, font=font)
        w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    except AttributeError:
        w, h = draw.textsize(texto, font=font)
    escala = getattr(draw, "_scale", 1)
    if escala != 1:
        return w / escala, h / escala
    return w, h


class ScaledDraw:
    def __init__(self, draw, scale):
        self._draw = draw
        self._scale = scale

    def _v(self, value):
        if isinstance(value, (int, float)):
            return int(round(value * self._scale))
        if isinstance(value, tuple):
            return tuple(self._v(v) for v in value)
        if isinstance(value, list):
            return [self._v(v) for v in value]
        return value

    def line(self, xy, **kwargs):
        if "width" in kwargs:
            kwargs["width"] = max(1, self._v(kwargs["width"]))
        return self._draw.line(self._v(xy), **kwargs)

    def rectangle(self, xy, **kwargs):
        if "width" in kwargs:
            kwargs["width"] = max(1, self._v(kwargs["width"]))
        return self._draw.rectangle(self._v(xy), **kwargs)

    def rounded_rectangle(self, xy, radius=0, **kwargs):
        if "width" in kwargs:
            kwargs["width"] = max(1, self._v(kwargs["width"]))
        return self._draw.rounded_rectangle(self._v(xy), radius=self._v(radius), **kwargs)

    def polygon(self, xy, **kwargs):
        return self._draw.polygon(self._v(xy), **kwargs)

    def ellipse(self, xy, **kwargs):
        if "width" in kwargs:
            kwargs["width"] = max(1, self._v(kwargs["width"]))
        return self._draw.ellipse(self._v(xy), **kwargs)

    def text(self, xy, text, **kwargs):
        return self._draw.text(self._v(xy), text, **kwargs)

    def textbbox(self, xy, text, **kwargs):
        return self._draw.textbbox(self._v(xy), text, **kwargs)

def partir_texto(texto, font, max_width, draw):
    palabras = texto.split()
    lineas = []
    linea_actual = ""
    for palabra in palabras:
        test = (linea_actual + " " + palabra).strip()
        w, _ = medir_texto(draw, test, font)
        if w > max_width and linea_actual:
            lineas.append(linea_actual)
            linea_actual = palabra
        else:
            linea_actual = test
    if linea_actual:
        lineas.append(linea_actual)
    return lineas


def recortar_texto(draw, texto, font, max_width):
    if medir_texto(draw, texto, font)[0] <= max_width:
        return texto
    base = texto.strip()
    while base and medir_texto(draw, base + "...", font)[0] > max_width:
        base = base[:-1].rstrip()
    return (base + "...") if base else "..."


def lineas_medalla(draw, texto, font, max_width):
    lineas = partir_texto(texto, font, max_width, draw)
    if len(lineas) <= 2:
        return [recortar_texto(draw, linea, font, max_width) for linea in lineas]
    return [
        recortar_texto(draw, lineas[0], font, max_width),
        recortar_texto(draw, " ".join(lineas[1:]), font, max_width),
    ]


def iniciales_rol(nombre):
    limpio = nombre_dino_desde_corona(nombre) if es_corona(nombre) else limpiar_nombre_rol(nombre)
    palabras = [p for p in re.split(r"\s+", limpio) if p]
    if not palabras:
        return "EXT"
    if len(palabras) == 1:
        return palabras[0][:3].upper()
    return "".join(p[0] for p in palabras[:3]).upper()

@bot.event
async def on_ready():
    restaurados = 0
    for duelo in cargar_duelos():
        if duelo.get("status") != "pendiente":
            continue
        message_id = duelo.get("message_id")
        if not message_id:
            continue
        try:
            bot.add_view(DueloView(duelo["id"]), message_id=int(message_id))
            restaurados += 1
        except Exception as e:
            print(f"No pude restaurar botones del duelo {duelo.get('id')}: {e}")

    try:
        synced = await bot.tree.sync()
        print(f"Comandos slash sincronizados: {len(synced)}")
    except Exception as e:
        print(f"Error al sincronizar comandos slash: {e}")
    print(f"Duelos pendientes restaurados con botones: {restaurados}")
    salon = cargar_salon()
    if salon.get("message_id"):
        for guild in bot.guilds:
            try:
                await actualizar_salon_reyes(guild, crear_si_falta=False)
                print(f"Salon de reyes actualizado en {guild.name}")
            except Exception as e:
                print(f"No pude actualizar salon de reyes en {guild.name}: {e}")
    print(f'Bot listo como {bot.user}')


@bot.tree.command(name="misroles", description="Muestra que roles de medallas detecta el bot")
async def misroles(interaction: discord.Interaction, usuario: discord.Member = None):
    usuario = await obtener_miembro(interaction, usuario)
    roles = await roles_visibles(usuario, interaction.guild)
    roles_todos = [role.name for role in roles]
    guild_roles = [role.name for role in interaction.guild.roles if role.name != "@everyone"] if interaction.guild else []
    if interaction.guild and not guild_roles:
        try:
            guild_roles = [role.name for role in await interaction.guild.fetch_roles() if role.name != "@everyone"]
        except Exception as e:
            guild_roles = [f"Error consultando roles: {e}"]
    raw_ids = list(getattr(usuario, "_roles", []) or [])

    if roles_todos:
        detectados = "\n".join(f"- {nombre}" for nombre in roles_todos[:25])
    else:
        detectados = "No veo roles en este usuario."

    todos = ", ".join(roles_todos[:30]) if roles_todos else "Sin roles visibles."
    mensaje = (
        f"Roles que contaran como medallas para {usuario.display_name}:\n{detectados}\n\n"
        f"Roles visibles por el bot:\n{todos}\n\n"
        f"IDs internos de roles del usuario: {len(raw_ids)}\n"
        f"Roles existentes en el servidor que el bot conoce: {len(guild_roles)}\n"
        f"Servidores conectados del bot: {len(bot.guilds)}"
    )
    await interaction.response.send_message(mensaje[:1900], ephemeral=True)


@bot.tree.command(name="retar", description="Reta a otro miembro por una corona")
@app_commands.describe(rival="Miembro que peleara por una corona libre", corona="Corona libre, ejemplo: styra, stego, rex")
@app_commands.autocomplete(corona=autocompletar_corona_libre)
async def retar(interaction: discord.Interaction, rival: discord.Member, corona: str):
    if not interaction.guild:
        await interaction.response.send_message("Este comando solo funciona dentro del servidor.", ephemeral=True)
        return
    if rival.bot:
        await interaction.response.send_message("No puedes retar a un bot.", ephemeral=True)
        return
    if rival.id == interaction.user.id:
        await interaction.response.send_message("No puedes retarte a ti mismo.", ephemeral=True)
        return

    await interaction.response.defer(thinking=True)

    role = await buscar_rol_corona(interaction.guild, corona)
    if not role:
        await interaction.followup.send(
            "No encontre esa corona en los roles del servidor. Prueba con el nombre exacto del rol, por ejemplo `Rey de los Styras`.",
            ephemeral=True,
        )
        return

    duelos = cargar_duelos()
    activo = duelo_activo_por_corona(duelos, interaction.guild.id, role.id)
    if activo:
        await interaction.followup.send(
            f"Ya existe un duelo pendiente o aceptado por **{role.name}**. ID: `{activo.get('id')}`.",
            ephemeral=True,
        )
        return

    retador = await obtener_miembro(interaction, interaction.user)
    rival = await obtener_miembro(interaction, rival)

    duenios = await miembros_con_rol(interaction.guild, role)
    retador_tiene_corona = await miembro_tiene_rol(retador, role, interaction.guild)

    if retador_tiene_corona:
        await interaction.followup.send("Ya tienes esa corona. No necesitas retar por ella.", ephemeral=True)
        return

    if duenios:
        nombres = ", ".join(m.mention for m in duenios[:5])
        await interaction.followup.send(
            f"Esa corona ya esta ocupada por {nombres}. Para retarla usa `/retar_corona {nombre_dino_desde_corona(role.name)}`.",
            ephemeral=True,
        )
        return

    motivo = "Corona libre: duelo por vacante"
    duelo = {
        "id": siguiente_duelo_id(duelos),
        "guild_id": interaction.guild.id,
        "channel_id": interaction.channel_id,
        "message_id": None,
        "corona_role_id": role.id,
        "corona_nombre": role.name,
        "dino_nombre": nombre_dino_desde_corona(role.name),
        "retador_id": interaction.user.id,
        "rival_id": rival.id,
        "status": "pendiente",
        "motivo": motivo,
        "tipo": "corona_libre",
        "created_at": ahora_iso(),
        "accepted_at": None,
        "winner_id": None,
        "closed_at": None,
    }
    duelos.append(duelo)
    guardar_duelos(duelos)

    canal_duelos = canal_duelos_rey(interaction.guild)
    if not canal_duelos:
        duelos.remove(duelo)
        guardar_duelos(duelos)
        await interaction.followup.send("No encontre el canal #duelos-rey para publicar el reto.", ephemeral=True)
        return

    msg = await canal_duelos.send(
        content=f"{rival.mention}, tienes un reto de {interaction.user.mention}.",
        embed=crear_embed_duelo(duelo),
        view=DueloView(duelo["id"]),
        allowed_mentions=discord.AllowedMentions(users=True, everyone=False, roles=False),
    )
    duelo["channel_id"] = canal_duelos.id
    duelo["message_id"] = msg.id
    guardar_duelos(duelos)
    await interaction.followup.send(f"Reto publicado en <#{canal_duelos.id}>.", ephemeral=True)


@bot.tree.command(name="retar_corona", description="Reta al duenio actual de una corona")
@app_commands.describe(corona="Corona ocupada, ejemplo: rex, daspleto, styra")
@app_commands.autocomplete(corona=autocompletar_corona_ocupada)
async def retar_corona(interaction: discord.Interaction, corona: str):
    if not interaction.guild:
        await interaction.response.send_message("Este comando solo funciona dentro del servidor.", ephemeral=True)
        return

    await interaction.response.defer(thinking=True)

    role = await buscar_rol_corona(interaction.guild, corona)
    if not role:
        await interaction.followup.send(
            "No encontre esa corona en los roles del servidor. Prueba con el nombre exacto del rol.",
            ephemeral=True,
        )
        return

    retador = await obtener_miembro(interaction, interaction.user)
    if await miembro_tiene_rol(retador, role, interaction.guild):
        await interaction.followup.send("Ya tienes esa corona. No necesitas retarla.", ephemeral=True)
        return

    duenios = await miembros_con_rol(interaction.guild, role)
    if not duenios:
        await interaction.followup.send(
            f"La corona de **{nombre_dino_desde_corona(role.name)}** esta libre. Usa `/retar @jugador {nombre_dino_desde_corona(role.name)}` para acordar un duelo por vacante.",
            ephemeral=True,
        )
        return
    if len(duenios) > 1:
        nombres = ", ".join(m.mention for m in duenios[:8])
        await interaction.followup.send(
            f"Esa corona aparece en mas de un miembro: {nombres}. Primero dejen un solo duenio o reta a uno exacto con `/retar`.",
            ephemeral=True,
        )
        return

    rival = duenios[0]
    duelos = cargar_duelos()
    activo = duelo_activo_por_corona(duelos, interaction.guild.id, role.id)
    if activo:
        await interaction.followup.send(
            f"Ya existe un duelo pendiente o aceptado por **{role.name}**. ID: `{activo.get('id')}`.",
            ephemeral=True,
        )
        return

    duelo = {
        "id": siguiente_duelo_id(duelos),
        "guild_id": interaction.guild.id,
        "channel_id": interaction.channel_id,
        "message_id": None,
        "corona_role_id": role.id,
        "corona_nombre": role.name,
        "dino_nombre": nombre_dino_desde_corona(role.name),
        "retador_id": interaction.user.id,
        "rival_id": rival.id,
        "status": "pendiente",
        "motivo": "Reto automatico al duenio actual",
        "tipo": "corona_ocupada",
        "created_at": ahora_iso(),
        "accepted_at": None,
        "winner_id": None,
        "closed_at": None,
    }
    duelos.append(duelo)
    guardar_duelos(duelos)

    canal_duelos = canal_duelos_rey(interaction.guild)
    if not canal_duelos:
        duelos.remove(duelo)
        guardar_duelos(duelos)
        await interaction.followup.send("No encontre el canal #duelos-rey para publicar el reto.", ephemeral=True)
        return

    msg = await canal_duelos.send(
        content=(
            f"{rival.mention}, {interaction.user.mention} te reta por la corona de "
            f"**{duelo['dino_nombre']}**. Como rey regente puedes aceptar el duelo o abdicar la corona."
        ),
        embed=crear_embed_duelo(duelo),
        view=DueloView(duelo["id"]),
        allowed_mentions=discord.AllowedMentions(users=True, everyone=False, roles=False),
    )
    duelo["channel_id"] = canal_duelos.id
    duelo["message_id"] = msg.id
    guardar_duelos(duelos)
    await interaction.followup.send(f"Reto publicado en <#{canal_duelos.id}>.", ephemeral=True)


@bot.tree.command(name="aceptar_duelo", description="Acepta un duelo pendiente")
async def aceptar_duelo(interaction: discord.Interaction, duelo_id: int):
    duelos = cargar_duelos()
    duelo = buscar_duelo(duelos, duelo_id)
    if not duelo:
        await interaction.response.send_message("No encontre ese duelo.", ephemeral=True)
        return
    if interaction.user.id != int(duelo.get("rival_id")):
        await interaction.response.send_message("Solo el rival puede aceptar este duelo.", ephemeral=True)
        return
    if duelo.get("status") != "pendiente":
        await interaction.response.send_message("Ese duelo ya no esta pendiente.", ephemeral=True)
        return

    duelo["status"] = "aceptado"
    duelo["accepted_at"] = ahora_iso()
    guardar_duelos(duelos)
    await editar_mensaje_duelo(
        interaction.guild,
        duelo,
        content="Duelo aceptado. Ahora un lider debe usar /ganador cuando terminen.",
        embed=crear_embed_duelo(duelo),
        view=None,
    )
    await interaction.response.send_message("Duelo aceptado en #duelos-rey.", ephemeral=True)


@bot.tree.command(name="rechazar_duelo", description="Rechaza un duelo pendiente")
async def rechazar_duelo(interaction: discord.Interaction, duelo_id: int):
    if not interaction.guild:
        await interaction.response.send_message("Este comando solo funciona dentro del servidor.", ephemeral=True)
        return

    miembro = await obtener_miembro(interaction, interaction.user)
    if not await es_lider_clan(miembro, interaction.guild):
        await interaction.response.send_message("Solo Lideres o Lideres Fundadores pueden cancelar un duelo.", ephemeral=True)
        return

    duelos = cargar_duelos()
    duelo = buscar_duelo(duelos, duelo_id)
    if not duelo:
        await interaction.response.send_message("No encontre ese duelo.", ephemeral=True)
        return
    if duelo.get("status") != "pendiente":
        await interaction.response.send_message("Ese duelo ya no esta pendiente.", ephemeral=True)
        return

    duelo["status"] = "cancelado"
    duelo["closed_at"] = ahora_iso()
    guardar_duelos(duelos)
    await interaction.response.send_message(embed=crear_embed_duelo(duelo))


@bot.tree.command(name="ceder_corona", description="Abdica la corona al retador de un duelo")
async def ceder_corona(interaction: discord.Interaction, duelo_id: int):
    if not interaction.guild:
        await interaction.response.send_message("Este comando solo funciona dentro del servidor.", ephemeral=True)
        return

    duelos = cargar_duelos()
    duelo = buscar_duelo(duelos, duelo_id)
    if not duelo:
        await interaction.response.send_message("No encontre ese duelo.", ephemeral=True)
        return
    if duelo.get("status") != "pendiente":
        await interaction.response.send_message("Ese duelo ya no esta pendiente.", ephemeral=True)
        return
    if interaction.user.id != int(duelo.get("rival_id")):
        await interaction.response.send_message("Solo el rey regente puede abdicar la corona.", ephemeral=True)
        return

    await interaction.response.defer(thinking=True)

    role = interaction.guild.get_role(int(duelo.get("corona_role_id")))
    if not role:
        role = await buscar_rol_corona(interaction.guild, duelo.get("corona_nombre", ""))
    rival = await obtener_miembro(interaction, interaction.user)
    if not role or not await miembro_tiene_rol(rival, role, interaction.guild):
        await interaction.followup.send("Solo el rey regente puede abdicar esa corona.", ephemeral=True)
        return

    ganador = interaction.guild.get_member(int(duelo["retador_id"]))
    if not ganador:
        ganador = await interaction.guild.fetch_member(int(duelo["retador_id"]))

    try:
        await asignar_corona_duelo(interaction.guild, duelo, ganador, f"Corona abdicada en duelo #{duelo_id}")
    except discord.Forbidden:
        await interaction.followup.send(
            "No pude mover la corona. Dale al bot permiso `Gestionar roles` y pon el rol del bot por encima de las coronas.",
            ephemeral=True,
        )
        return
    except Exception as e:
        await interaction.followup.send(f"No pude abdicar la corona: {e}", ephemeral=True)
        return

    duelo["status"] = "finalizado"
    duelo["winner_id"] = ganador.id
    duelo["closed_at"] = ahora_iso()
    duelo["cedida"] = True
    guardar_duelos(duelos)
    await borrar_mensaje_duelo(interaction.guild, duelo)
    try:
        await actualizar_salon_reyes(interaction.guild, duelo=duelo)
    except Exception as e:
        print(f"No pude actualizar salon de reyes: {e}")
    aviso = ""
    try:
        await anunciar_resultado_duelo(interaction, duelo, ganador, abdicacion=True)
    except Exception as e:
        aviso = f"\nNo pude publicar en #duelos-rey: {e}"
    await interaction.followup.send(embed=crear_embed_duelo(duelo))
    if aviso:
        await interaction.followup.send(aviso, ephemeral=True)


@bot.tree.command(name="duelos", description="Muestra los duelos pendientes y aceptados")
async def duelos_cmd(interaction: discord.Interaction):
    if not interaction.guild:
        await interaction.response.send_message("Este comando solo funciona dentro del servidor.", ephemeral=True)
        return

    duelos = [
        duelo for duelo in cargar_duelos()
        if str(duelo.get("guild_id")) == str(interaction.guild.id)
        and duelo.get("status") in ("pendiente", "aceptado")
    ]
    if not duelos:
        await interaction.response.send_message("No hay duelos pendientes o aceptados.", ephemeral=True)
        return

    lineas = []
    for duelo in duelos[:15]:
        lineas.append(
            f"`{duelo['id']}` - **{duelo.get('corona_nombre')}** - "
            f"{nombre_limpio_mencion(duelo['retador_id'])} vs {nombre_limpio_mencion(duelo['rival_id'])} "
            f"({describir_estado_duelo(duelo.get('status'))})"
        )
    await interaction.response.send_message("\n".join(lineas), ephemeral=True)


@bot.tree.command(name="salon_crear", description="Crea o recrea el mensaje oficial del Salon de Reyes")
async def salon_crear(interaction: discord.Interaction):
    if not interaction.guild:
        await interaction.response.send_message("Este comando solo funciona dentro del servidor.", ephemeral=True)
        return
    miembro = await obtener_miembro(interaction, interaction.user)
    if not await es_lider_clan(miembro, interaction.guild):
        await interaction.response.send_message("Solo Lideres o Lideres Fundadores pueden crear el salon.", ephemeral=True)
        return

    await interaction.response.defer(thinking=True, ephemeral=True)
    try:
        mensaje = await actualizar_salon_reyes(interaction.guild, crear_si_falta=True)
    except Exception as e:
        await interaction.followup.send(f"No pude crear el Salon de Reyes: {e}", ephemeral=True)
        return
    await interaction.followup.send(f"Salon de Reyes listo en <#{mensaje.channel.id}>.", ephemeral=True)


@bot.tree.command(name="salon_actualizar", description="Actualiza manualmente el Salon de Reyes")
async def salon_actualizar(interaction: discord.Interaction):
    if not interaction.guild:
        await interaction.response.send_message("Este comando solo funciona dentro del servidor.", ephemeral=True)
        return
    miembro = await obtener_miembro(interaction, interaction.user)
    if not await es_lider_clan(miembro, interaction.guild):
        await interaction.response.send_message("Solo Lideres o Lideres Fundadores pueden actualizar el salon.", ephemeral=True)
        return

    await interaction.response.defer(thinking=True, ephemeral=True)
    try:
        mensaje = await actualizar_salon_reyes(interaction.guild, crear_si_falta=True)
    except Exception as e:
        await interaction.followup.send(f"No pude actualizar el Salon de Reyes: {e}", ephemeral=True)
        return
    await interaction.followup.send(f"Salon de Reyes actualizado en <#{mensaje.channel.id}>.", ephemeral=True)


@bot.tree.command(name="cancelar_duelo", description="Cancela un duelo")
async def cancelar_duelo(interaction: discord.Interaction, duelo_id: int):
    if not interaction.guild:
        await interaction.response.send_message("Este comando solo funciona dentro del servidor.", ephemeral=True)
        return

    duelos = cargar_duelos()
    duelo = buscar_duelo(duelos, duelo_id)
    if not duelo:
        await interaction.response.send_message("No encontre ese duelo.", ephemeral=True)
        return
    if duelo.get("status") not in ("pendiente", "aceptado"):
        await interaction.response.send_message("Ese duelo ya esta cerrado.", ephemeral=True)
        return

    miembro = await obtener_miembro(interaction, interaction.user)
    if not await es_lider_clan(miembro, interaction.guild):
        await interaction.response.send_message("Solo Lideres o Lideres Fundadores pueden cancelar ese duelo.", ephemeral=True)
        return

    duelo["status"] = "cancelado"
    duelo["closed_at"] = ahora_iso()
    guardar_duelos(duelos)
    await interaction.response.send_message(embed=crear_embed_duelo(duelo))


@bot.tree.command(name="ganador", description="Un lider asigna el ganador de un duelo y mueve la corona")
@app_commands.describe(duelo_id="ID del duelo", ganador="Miembro que gano el duelo")
async def ganador(interaction: discord.Interaction, duelo_id: int, ganador: discord.Member):
    if not interaction.guild:
        await interaction.response.send_message("Este comando solo funciona dentro del servidor.", ephemeral=True)
        return

    lider = await obtener_miembro(interaction, interaction.user)
    if not await es_lider_clan(lider, interaction.guild):
        await interaction.response.send_message("Solo Lideres o Lideres Fundadores pueden asignar ganador.", ephemeral=True)
        return

    duelos = cargar_duelos()
    duelo = buscar_duelo(duelos, duelo_id)
    if not duelo:
        await interaction.response.send_message("No encontre ese duelo.", ephemeral=True)
        return
    if duelo.get("status") != "aceptado":
        await interaction.response.send_message("Ese duelo debe estar aceptado antes de asignar ganador.", ephemeral=True)
        return
    if ganador.id not in (int(duelo.get("retador_id")), int(duelo.get("rival_id"))):
        await interaction.response.send_message("El ganador debe ser uno de los dos participantes.", ephemeral=True)
        return

    await interaction.response.defer(thinking=True)

    ganador = await obtener_miembro(interaction, ganador)
    try:
        await asignar_corona_duelo(interaction.guild, duelo, ganador, f"Gano duelo #{duelo_id}")
    except discord.Forbidden:
        await interaction.followup.send(
            "No pude mover la corona. Dale al bot permiso `Gestionar roles` y pon el rol del bot por encima de las coronas.",
            ephemeral=True,
        )
        return
    except Exception as e:
        await interaction.followup.send(f"No pude mover la corona: {e}", ephemeral=True)
        return

    duelo["status"] = "finalizado"
    duelo["winner_id"] = ganador.id
    duelo["closed_at"] = ahora_iso()
    guardar_duelos(duelos)
    await borrar_mensaje_duelo(interaction.guild, duelo)
    try:
        await actualizar_salon_reyes(interaction.guild, duelo=duelo)
    except Exception as e:
        print(f"No pude actualizar salon de reyes: {e}")
    aviso = ""
    try:
        await anunciar_resultado_duelo(interaction, duelo, ganador)
    except Exception as e:
        aviso = f"\nNo pude publicar en #duelos-rey: {e}"
    await interaction.followup.send(embed=crear_embed_duelo(duelo))
    if aviso:
        await interaction.followup.send(aviso, ephemeral=True)


@bot.tree.command(name="perfil", description="Muestra tu Medallero de Discord")
async def perfil(interaction: discord.Interaction, usuario: discord.Member = None):
    try:
        await interaction.response.defer(thinking=True)  # thinking=True es clave para slash commands en Replit

        usuario = await obtener_miembro(interaction, usuario)
        roles = await roles_visibles(usuario, interaction.guild)
        print(f"/perfil {usuario}: medallas={len(roles)} raw_roles={len(list(getattr(usuario, '_roles', []) or []))}")
        if roles:
            print("Roles visibles: " + ", ".join(role.name for role in roles))

        medallas_por_fila = 4
        tam_medalla = 68
        celda_ancho = 156
        celda_alto = 152
        margen = 34
        header_alto = 154
        max_text_width = celda_ancho - 18

        cantidad_medallas = len(roles)
        filas = ((cantidad_medallas - 1) // medallas_por_fila) + 1 if cantidad_medallas else 0
        ancho = 860
        alto = header_alto + (filas * celda_alto if filas else 120) + 76

        escala = 2
        resample_hd = getattr(Image, "Resampling", Image).LANCZOS
        img = Image.new('RGBA', (ancho * escala, alto * escala), color=(12, 13, 16, 255))
        draw = ScaledDraw(ImageDraw.Draw(img), escala)
        for y_bg in range(alto):
            shade = int(18 + (y_bg / max(1, alto)) * 18)
            draw.line((0, y_bg, ancho, y_bg), fill=(shade, 18, 20, 255))
        draw.rectangle((0, 0, ancho, 8), fill=(204, 27, 27, 255))
        draw.polygon([(ancho - 230, 0), (ancho, 0), (ancho, 145), (ancho - 310, 74)], fill=(35, 8, 8, 210))
        draw.polygon([(0, alto - 105), (250, alto), (0, alto)], fill=(20, 45, 20, 120))
        draw.rounded_rectangle((14, 14, ancho - 14, alto - 14), radius=14, outline=(64, 67, 70, 255), width=2)
        draw.rounded_rectangle((margen, 28, ancho - margen, header_alto - 20), radius=12, fill=(19, 21, 24, 235), outline=(207, 38, 38, 160), width=2)

        coronas = sum(1 for r in roles if es_corona(r.name))

        avatar_tam = 98
        avatar_x = margen + 24
        avatar_y = 42
        avatar_url = usuario.display_avatar.url
        try:
            avatar_bytes = requests.get(avatar_url).content
            avatar_img = Image.open(io.BytesIO(avatar_bytes)).resize((avatar_tam * escala, avatar_tam * escala), resample_hd).convert("RGBA")
        except Exception as e:
            print("Error descargando avatar:", e)
            avatar_img = Image.new("RGBA", (avatar_tam * escala, avatar_tam * escala), (80,80,80,255))
        mask = Image.new('L', (avatar_tam * escala, avatar_tam * escala), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, avatar_tam * escala, avatar_tam * escala), fill=255)
        avatar_circular = Image.new('RGBA', (avatar_tam * escala, avatar_tam * escala), (0, 0, 0, 0))
        avatar_circular.paste(avatar_img, (0, 0), mask)
        draw.ellipse((avatar_x - 5, avatar_y - 5, avatar_x + avatar_tam + 5, avatar_y + avatar_tam + 5), fill=(218, 183, 56, 255))
        draw.ellipse((avatar_x - 1, avatar_y - 1, avatar_x + avatar_tam + 1, avatar_y + avatar_tam + 1), fill=(8, 9, 10, 255))
        img.paste(avatar_circular, (avatar_x * escala, avatar_y * escala), avatar_circular)

        try:
            font_name = ImageFont.truetype("arialbd.ttf", 34 * escala)
            font_section = ImageFont.truetype("arialbd.ttf", 22 * escala)
            font_stat = ImageFont.truetype("arialbd.ttf", 17 * escala)
            font_medal = ImageFont.truetype("arial.ttf", 14 * escala)
            font_small = ImageFont.truetype("arial.ttf", 14 * escala)
        except:
            font_name = ImageFont.load_default()
            font_section = ImageFont.load_default()
            font_stat = ImageFont.load_default()
            font_medal = ImageFont.load_default()
            font_small = ImageFont.load_default()

        nombre = str(usuario.display_name)
        while medir_texto(draw, nombre, font_name)[0] > 440 and getattr(font_name, "size", 18) > 22 * escala:
            font_name = ImageFont.truetype("arialbd.ttf", font_name.size - (2 * escala))
        w, h = medir_texto(draw, nombre, font_name)
        text_x = avatar_x + avatar_tam + 28
        draw.text((text_x + 2, 54 + 2), nombre, font=font_name, fill=(0, 0, 0, 160))
        draw.text((text_x, 54), nombre, font=font_name, fill=(250, 250, 246, 255))
        draw.text((text_x, 92), "Medallero del clan EXTINCION", font=font_small, fill=(170, 174, 180, 255))

        stat_y = 112
        stats = [(f"{coronas} Coronas", (218, 183, 56)), (f"{len(roles)} Medallas", (74, 220, 95))]
        stat_x = text_x
        for texto_stat, color in stats:
            sw, _ = medir_texto(draw, texto_stat, font_stat)
            draw.rounded_rectangle((stat_x, stat_y, stat_x + sw + 28, stat_y + 30), radius=10, fill=(8, 9, 10, 235), outline=(*color, 210), width=1)
            draw.text((stat_x + 14, stat_y + 7), texto_stat, font=font_stat, fill=(*color, 255))
            stat_x += sw + 42

        section_y = header_alto + 6
        draw.text((margen, section_y), "MEDALLAS", font=font_section, fill=(240, 240, 235, 255))
        draw.line((margen, section_y + 32, ancho - margen, section_y + 32), fill=(204, 27, 27, 180), width=2)

        y_medallas = section_y + 48
        if not roles:
            box_y = y_medallas + 6
            draw.rounded_rectangle((margen, box_y, ancho - margen, box_y + 78), radius=12, fill=(18, 20, 23, 235), outline=(90, 94, 98, 180), width=1)
            mensaje = "Sin medallas asignadas todavia"
            detalle = "Cuando tengas roles de coronas o insignias, apareceran aqui."
            mw, _ = medir_texto(draw, mensaje, font_stat)
            dw, _ = medir_texto(draw, detalle, font_small)
            draw.text(((ancho - mw) // 2, box_y + 18), mensaje, font=font_stat, fill=(245, 215, 91, 255))
            draw.text(((ancho - dw) // 2, box_y + 45), detalle, font=font_small, fill=(165, 170, 176, 255))

        for idx, role in enumerate(roles):
            fila = idx // medallas_por_fila
            col = idx % medallas_por_fila
            medallas_en_esta_fila = min(medallas_por_fila, cantidad_medallas- fila*medallas_por_fila)
            fila_ancho = medallas_en_esta_fila * celda_ancho
            x_inicio = (ancho - fila_ancho) // 2
            celda_x = x_inicio + col * celda_ancho
            celda_y = y_medallas + fila * celda_alto
            x = celda_x + (celda_ancho - tam_medalla) // 2
            y = celda_y + 8

            draw.rounded_rectangle((celda_x + 6, celda_y, celda_x + celda_ancho - 6, celda_y + celda_alto - 10), radius=10, fill=(18, 20, 23, 238), outline=(76, 80, 85, 200), width=1)

            insignia_path = insignia_para_rol(role.name)
            insignia_path = resource_path(insignia_path) if insignia_path else None
            if insignia_path and insignia_path.exists():
                try:
                    insignia_img = Image.open(insignia_path).resize((tam_medalla * escala, tam_medalla * escala), resample_hd).convert("RGBA")
                    img.paste(insignia_img, (x * escala, y * escala), insignia_img)
                except Exception as e:
                    print(f"Error abriendo imagen de insignia: {e}")
            else:
                draw.ellipse((x + 7, y + 7, x + tam_medalla - 7, y + tam_medalla - 7), fill=(35, 29, 18, 255), outline=(218, 183, 56, 210), width=2)
                draw.ellipse((x + 14, y + 14, x + tam_medalla - 14, y + tam_medalla - 14), fill=(16, 18, 21, 255), outline=(90, 76, 28, 180), width=1)
                iniciales = iniciales_rol(role.name)
                iw, ih = medir_texto(draw, iniciales, font_stat)
                draw.text((x + (tam_medalla - iw) // 2, y + (tam_medalla - ih) // 2 - 2), iniciales, font=font_stat, fill=(245, 215, 91, 255))
            txt = role.name
            lineas = lineas_medalla(draw, txt, font_medal, max_text_width)
            y_text = y + tam_medalla + 8
            for linea in lineas:
                w3, h3 = medir_texto(draw, linea, font_medal)
                draw.text((celda_x + (celda_ancho - w3) // 2, y_text), linea, font=font_medal, fill=(230, 232, 235, 255))
                y_text += h3 + 2

        draw.text((ancho - 54, alto - 30), "v5 HD", font=font_small, fill=(150, 154, 160, 200))

        with io.BytesIO() as image_binary:
            img.save(image_binary, 'PNG')
            image_binary.seek(0)
            await interaction.followup.send(file=discord.File(fp=image_binary, filename='perfil.png'))

    except Exception as e:
        print("ERROR en /perfil:", e)
        await interaction.followup.send("Ocurrió un error interno: " + str(e))

def pausar_y_salir(codigo=1):
    if sys.stdin.isatty():
        input("Presiona Enter para cerrar...")
    sys.exit(codigo)


token = os.environ.get("DISCORD_TOKEN", "").strip()
if not token:
    print("Falta el token del bot.")
    print(f"Carpeta del ejecutable: {app_dir()}")
    print(f"Carpeta de datos: {data_dir()}")
    print("")
    print("Opcion facil:")
    print("1. Crea un archivo llamado TOKEN.txt junto al ejecutable.")
    print("2. Pega dentro solo el token del bot.")
    print("")
    print("Opcion .env:")
    print("DISCORD_TOKEN=tu_token_del_bot")
    pausar_y_salir()

print("Iniciando EXTINCION BOT...")
print("Si todo esta bien, en unos segundos aparecera: Bot listo como ...")

try:
    bot.run(token)
except discord.LoginFailure:
    print("")
    print("El token no es valido. Copia de nuevo el token desde Discord Developer Portal > Bot > Reset Token.")
    pausar_y_salir()
except discord.PrivilegedIntentsRequired:
    print("")
    print("Falta activar el Intent de miembros del servidor en Discord Developer Portal > Bot.")
    pausar_y_salir()
except KeyboardInterrupt:
    print("Bot detenido.")
except Exception as e:
    print("")
    print("No se pudo iniciar el bot.")
    print(str(e))
    pausar_y_salir()
