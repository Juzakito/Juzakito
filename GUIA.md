# Guía del panel

El README de perfil se genera automáticamente. No lo edites a mano: la automatización lo sobrescribe.

## Archivos que puedes editar

| Archivo | Qué contiene |
|---|---|
| `profile.json` | Nombre, enlaces y filas del banner |
| `projects.json` | Proyectos: nombre, repositorio, descripción, etiquetas y logo |

## Agentes

Son scripts de Python.

| Script | Función |
|---|---|
| `portrait_agent.py` | Descarga el avatar de GitHub |
| `data_agent.py` | Lee datos de GitHub |
| `render_agent.py` | Genera el banner y ejecuta los tres agentes siguientes |
| `stats_agent.py` | Genera las tarjetas de estadísticas y lenguajes |
| `projects_agent.py` | Genera las tarjetas de proyectos |
| `readme_agent.py` | Escribe el README |

## Actualización

El flujo **Update profile panel** está programado cada 6 horas. También se puede ejecutar desde **Actions**.

## Ten en cuenta

- El código QR está precalculado en `render_agent.py`. Si cambia el enlace de LinkedIn, hay que generarlo de nuevo.
- Para agregar un proyecto, añade su entrada en `projects.json`. Si usas un logo, sube la imagen a la raíz del repositorio.
