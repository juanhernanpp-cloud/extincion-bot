# EXTINCION BOT - Northflank

## Importante

No subas `TOKEN.txt` ni pegues tu token en GitHub. En Northflank agrega el token como secreto:

- Key: `DISCORD_TOKEN`
- Value: tu token real del bot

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
