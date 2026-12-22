# FastReading
FastReading es un programa desarrollado en Python para la realización de las prácticas sociales de la UFV.

Es útil para facilitar y acelerar la lectura de personas con distintas capacidades o niños con dificultades escolares: muestra el texto palabra a palabra, a la velocidad que elijas.

## Características
✅ Velocidad de lectura variable (de 5 a 600 palabras por minuto), con pausa más larga tras los signos de puntuación.

✅ Fuentes pensadas para leer mejor: OpenDyslexic, Atkinson Hyperlegible (baja visión), Lexend (fluidez lectora) y Andika (aprendizaje de la lectura), además de Roboto como fuente neutra. También puedes añadir carpetas con tus propias fuentes (.ttf / .otf).

✅ Tamaño de letra automático: el mayor que permite la ventana, y el mismo para todas las palabras del texto, sin saltos de escala.

✅ Opciones de legibilidad: espaciado entre letras ajustable y temas claro, oscuro, crema (bajo contraste) o según el sistema.

✅ Instaladores para Windows, macOS y Linux, sin necesidad de instalar Python.

✅ Manejable con teclado y compatible con lectores de pantalla.

✅ Abre archivos de texto (UTF-8, UTF-16 o Windows-1252) y recuerda el último texto, la palabra por la que ibas y los ajustes.

### Atajos de teclado (pestaña «Leer»)
| Tecla | Acción |
|---|---|
| Espacio | Iniciar / pausar |
| ← / → | Palabra anterior / siguiente |
| ↑ / ↓ | Más / menos velocidad |
| Inicio | Reiniciar |
| F11 | Pantalla completa |
| Esc | Salir de pantalla completa |

## Descargar
Descarga el instalador de tu sistema en la sección [Releases](https://github.com/javi22020/FastReading/releases):
- **Windows** 10 u 11: `.msi`
- **macOS** 14 (Sonoma) o posterior: `.dmg`
- **Linux** (Ubuntu 24.04 o Debian con glibc 2.34 o posterior): `.deb`

> Los instaladores aún no están firmados. En Windows, pulsa «Más información → Ejecutar de todas formas». En macOS, haz clic derecho sobre la app → «Abrir» la primera vez.

## Desarrollo
Requiere Python 3.11 o superior y [uv](https://docs.astral.sh/uv/).

```bash
uv sync                  # crea .venv con la app y las herramientas de desarrollo
uv run fastreading       # inicia la app
uv run pytest            # tests
uv run ruff check        # linter
uv run ruff format       # formato
```

Sin uv: `python -m venv .venv`, actívalo e instala con `pip install -e .`; después ejecuta `fastreading`.

### Crear instaladores
Se usa [Briefcase](https://briefcase.readthedocs.io/). Cada instalador debe generarse en su propio sistema operativo:

```bash
uv run briefcase dev                     # ejecutar como app empaquetada, sin instalador
uv run briefcase package windows         # en Windows → dist/*.msi
uv run briefcase package macOS           # en macOS   → dist/*.dmg
uv run briefcase package linux system    # en Linux   → dist/*.deb
```

En Linux, Briefcase exige usar el Python del sistema; si no coincide, añade `--target ubuntu:24.04` (usa Docker).

Lo más cómodo es dejar que lo haga GitHub Actions ([`.github/workflows/build.yml`](.github/workflows/build.yml)): ejecútalo a mano desde la pestaña *Actions*, o publica una etiqueta y los instaladores se adjuntarán a una Release:

```bash
git tag v3.0.0 && git push origin v3.0.0
```

Los ajustes del usuario se guardan en la carpeta de configuración del sistema (por ejemplo `~/.config/FastReading/ajustes.json` en Linux).

## Licencia
Código bajo licencia [MIT](LICENSE). Las fuentes incluidas mantienen sus propias licencias, que están en [`src/fastreading/resources/fonts/licencias`](src/fastreading/resources/fonts/licencias): SIL Open Font License 1.1 (Andika, Atkinson Hyperlegible, Lexend, OpenDyslexic) y Apache 2.0 (Roboto).
