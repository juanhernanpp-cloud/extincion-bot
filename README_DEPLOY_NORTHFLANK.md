# EXTINCION BOT - Hosting

## Importante

No subas `TOKEN.txt` ni pegues tu token en GitHub. En el hosting agrega el token como variable de entorno:

- Key: `DISCORD_TOKEN`
- Value: tu token real del bot

## Configuracion en Discloud

El repositorio ya incluye `discloud.config`:

```text
NAME=extincion-bot
TYPE=bot
MAIN=bot.py
RAM=512
VERSION=latest
APT=tools
```

En Discloud, usa el repo `juanhernanpp-cloud/extincion-bot` o sube el zip generado. En la configuracion agrega la variable de entorno `DISCORD_TOKEN` con el token real del bot.

## Configuracion en Northflank

1. Crea un servicio desde repositorio.
2. Selecciona este proyecto.
3. Northflank detectara el `Dockerfile`.
4. No necesitas puerto HTTP para este bot.
5. En Secrets agrega `DISCORD_TOKEN`.
6. Opcional pero recomendado: crea un volumen y montalo en `/data`.
7. Deploy.

## Comando de inicio

El contenedor arranca con:

```bash
python bot.py
```

## Nota sobre esta version

Este paquete usa el `bot.py` encontrado en la copia local del 30-05-2026 y los datos/insignias mas recientes del pendrive. El ejecutable del pendrive parece tener comandos de eventos mas nuevos, pero el codigo fuente `.py` de esa version no estaba en el pendrive.

## Datos persistentes

El contenedor usa `DATA_DIR=/data`. En el primer arranque copia `duelos.json` y `salon_reyes.json` desde el proyecto hacia `/data` si no existen. Si montas un volumen en `/data`, esos archivos se conservaran entre reinicios.
