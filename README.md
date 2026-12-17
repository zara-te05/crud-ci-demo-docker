# crud-docker-demo

La misma API REST de tareas de `crud-ci-demo` (FastAPI + SQLite), ahora corriendo en un contenedor Docker. El workflow de GitHub Actions solo ejecuta las pruebas unitarias; no hay deploy.

## Estructura

```
src/crud_app/              código (api.py = FastAPI, repository.py = CRUD SQLite, cli.py = CLI)
tests/                     pruebas con pytest
Dockerfile                 imagen en dos etapas (build del wheel -> imagen final slim)
docker-compose.yml         levanta la API en el puerto 8000 con un volumen para la base
.github/workflows/ci.yml   pipeline: solo pruebas unitarias
```

## Levantar con Docker Compose

```powershell
docker compose up -d --build
```

- Frontend: http://localhost:8000
- Documentación interactiva: http://localhost:8000/docs
- Salud: http://localhost:8000/health

Comandos útiles:

```powershell
docker compose ps              # estado (incluye el healthcheck)
docker compose logs -f api     # logs de uvicorn
docker compose down            # detener (los datos se conservan en el volumen)
docker compose down -v         # detener y BORRAR la base
```

Después de cambiar el código, vuelve a correr `docker compose up -d --build`.

## Levantar solo con Docker (sin Compose)

```powershell
docker build -t crud-docker-demo .
docker run -d --name crud-api -p 8000:8000 -v crud-data:/data crud-docker-demo
```

## Cómo está armada la imagen

- **Etapa build**: `python:3.12-slim` genera el wheel del paquete con `python -m build`.
- **Etapa final**: instala solo ese wheel (sin código fuente ni herramientas de build), corre como usuario `app` sin privilegios y arranca con `crud-api`.
- La base SQLite vive en `/data/tasks.db`, que es un volumen: sobrevive a reinicios y a reconstruir la imagen.
- `HEALTHCHECK` consulta `/health` cada 30 s.
- Variables de entorno: `HOST` (0.0.0.0), `PORT` (8000), `CRUD_DB_PATH` (/data/tasks.db). La API usa un solo worker porque SQLite admite un solo escritor.

## Endpoints

| Método | Ruta                | Descripción                                   |
|--------|---------------------|-----------------------------------------------|
| GET    | `/health`           | Estado y versión                              |
| GET    | `/stats`            | Totales y pendientes por prioridad            |
| GET    | `/tasks`            | Listar (filtros `done`, `priority`, `q`)      |
| POST   | `/tasks`            | Crear `{"title": "...", "priority"?}` → 201   |
| GET    | `/tasks/{id}`       | Ver una tarea                                 |
| PATCH  | `/tasks/{id}`       | Editar `{"title"?, "done"?, "priority"?}`     |
| DELETE | `/tasks/{id}`       | Borrar → 204                                  |
| DELETE | `/tasks/completed`  | Borrar las completadas                        |

## Pruebas unitarias

Local (Windows / PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

`pytest` exige al menos 80 % de cobertura.

## Pipeline

`.github/workflows/ci.yml` corre en cada push, en pull requests y a mano (`workflow_dispatch`). Tiene un solo job: instala el proyecto con Python 3.12 y ejecuta `pytest`. No construye imagen ni despliega nada, así que no necesita secrets ni variables de AWS.
