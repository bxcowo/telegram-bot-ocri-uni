# telegram-bot-ocri-uni

Bot que publica en el canal de Telegram [@convocatorias_uni](https://t.me/convocatorias_uni) cada nueva convocatoria del blog de la OCRI UNI ([cooperacion-uni.blogspot.com](https://cooperacion-uni.blogspot.com)).

Corre como un **Cloudflare Worker en Python**, con una base **D1** donde guarda las publicaciones ya enviadas para no repetirlas.

## Cómo funciona

1. Cada 30 minutos (cron `*/30 * * * *`) el Worker descarga el feed Atom del blog.
2. Compara las publicaciones con la tabla `publications` de D1.
3. Envía al canal las nuevas, de la más antigua a la más reciente: imagen de la publicación (en grande) con el título y el enlace como pie de foto. Si la imagen falla, manda solo el texto.
4. Registra cada publicación enviada con su fecha `notified_at`.

Límites por ejecución: máximo 20 envíos y 3.5 s entre mensajes. Así se respeta el límite de 50 subrequests del plan gratuito de Workers y el de unos 20 mensajes por minuto de Telegram. Si hay más pendientes, salen en el siguiente cron.

## Estructura

```
src/entry.py                          Worker: handler del cron (scheduled)
src/telegram_bot_ocri_uni/rss.py      Descarga del feed
src/telegram_bot_ocri_uni/xml_parser.py  Lectura del feed Atom
src/telegram_bot_ocri_uni/database.py Consultas a D1
src/telegram_bot_ocri_uni/telegram_service.py  Formato y envío a Telegram
scripts/seed_sql.py                   Marca el feed actual como ya enviado
schema.sql                            Tabla publications
wrangler.toml                         Configuración del Worker
```

## Requisitos

- [uv](https://docs.astral.sh/uv/) y Python 3.12+
- Node.js (para `wrangler`)
- Cuenta de Cloudflare y un bot de Telegram que sea **administrador** del canal con permiso para publicar.

```
uv sync
npm install
```

## Configuración

| Variable | Dónde | Descripción |
|---|---|---|
| `TELEGRAM_CHANNEL_ID` | `wrangler.toml` → `[vars]` | Canal destino (`@nombre` o ID `-100…`) |
| `TELEGRAM_BOT_TOKEN` | Secreto de Cloudflare / `.dev.vars` | Token del bot. **Nunca en `wrangler.toml`.** |
| `DRY_RUN` | Opcional | Con `1`, registra las publicaciones sin enviar mensajes |

En local, crea `.dev.vars` (está en `.gitignore`):

```
TELEGRAM_BOT_TOKEN=<token>
```

En Cloudflare:

```
npx wrangler secret put TELEGRAM_BOT_TOKEN
```

## Desarrollo local

```
npx wrangler d1 execute ocri-uni-db --local --file=schema.sql
npx wrangler dev --test-scheduled --var DRY_RUN:1
curl "http://localhost:8787/cdn-cgi/handler/scheduled"
```

Usa `DRY_RUN:1` para no publicar en el canal real mientras pruebas. `curl http://localhost:8787/` también ejecuta el bot y responde cuántas publicaciones procesó.

## Despliegue

Primera vez:

```
npx wrangler d1 execute ocri-uni-db --remote --file=schema.sql
npx wrangler secret put TELEGRAM_BOT_TOKEN
npx wrangler deploy
```

Si **no** quieres que el primer cron publique todo el feed actual (hasta 25 publicaciones), márcalo antes como ya enviado:

```
uv run python scripts/seed_sql.py > seed.sql            # --skip-latest N deja fuera las N más recientes
npx wrangler d1 execute ocri-uni-db --remote --file=seed.sql
```

Actualizaciones: `npx wrangler deploy`.

El Worker no tiene URL pública (`workers_dev = false`): solo lo ejecuta el cron.

## Monitoreo

Los logs están activados (`[observability]`). Se ven en el panel de Cloudflare → Workers → `telegram-bot-ocri-uni` → Logs, o en vivo con:

```
npx wrangler tail
```

Para reenviar una publicación, bórrala de D1 y espera al siguiente cron:

```
npx wrangler d1 execute ocri-uni-db --remote --command="DELETE FROM publications WHERE title LIKE '%texto%'"
```
