# Tarea 1/7 — Diagnóstico inicial de carga y rendimiento del Valle del Toqui

Fecha: 2026-12-14  
Base revisada: `main`, motor `index.html` (Babylon.js), modelo `assets/models/mundo_toqui.glb`, trazado `assets/tracks/toqui.json`.

## Alcance realmente inspeccionado
- `CLAUDE.md`, `README.md`, `docs/PROMPT_CHATGPT.md`, `docs/PROMPT_CHATGPT_PASOS.md`.
- `index.html`: `loadWorldAssets`, `warmWorld`, `go`, `go2`, `build`, `mkTrack`, integración de `WAC` y el bucle `engine.runRenderLoop`.
- `assets/tracks/toqui.json`, `assets/data/modelos.js`, `tests/smoke.cjs`, `scripts/lint.cjs`, `.github/workflows/tests.yml`.
- `art/blender/mundo_toqui.py`, `art/blender/_tex.py`, `art/blender/_lib.py`, `.github/workflows/assets.yml`.

## Hallazgos confirmados por lectura de código

### A. Carga del mundo y tiempo de espera
1. `loadWorldAssets(l)` descarga primero el JSON de pista y después carga el GLB completo con `SceneLoader.LoadAssetContainerAsync`. No hay carga progresiva por zonas: el contenedor completo debe descargarse y procesarse antes de seguir.
2. El porcentaje del indicador refleja el progreso del GLB solo si el evento reporta `lengthComputable`; no separa tiempo de descarga, parseo GLB, conversión de materiales, adjunción a escena ni preparación de shaders.
3. `warmWorld()` espera a `scene.isReady()` global (no solo al contenedor Toqui), con un límite de hasta 60 segundos y seis frames adicionales. Eso puede mantener la pantalla de carga aun cuando el recurso principal ya está cargado.
4. Durante la precarga, se pone `alwaysSelectAsActiveMesh=true` a todas las mallas del contenedor, lo que puede forzar trabajo de selección/render innecesario durante la preparación.
5. El `catch` de `go()` registra el error, pero después oculta el cargador, cambia `l.glb=null` y continúa con `go2()`. El jugador puede recibir un mundo alternativo sin una explicación visible; el error no queda convertido en un fallo de prueba obligatorio.

### B. Riesgos de integridad y materiales
6. El JSON se asigna a `TRK[id]` antes de terminar la carga GLB. El caché solo se considera completo cuando existen `TRK[id]` y `WAC[id]`, por lo que un fallo intermedio deja un estado parcial que no está validado ni limpiado explícitamente.
7. En `build()`, el GLB se adjunta a una raíz `world`, se normaliza la rotación de sus nodos raíz y se congela la matriz de mundo de cada malla. Esa normalización está documentada como necesaria para alinear el GLB y la pista física: no debe retirarse.
8. `warmWorld()` congela materiales de las mallas al final. La guía técnica del repositorio advierte que congelar materiales del mundo GLB puede dejar el terreno visualmente incorrecto; este punto es un conflicto real que requiere una prueba controlada antes de cambiarlo.
9. El GLB aplica colores de vértice y un factor de corrección de color; el código de pista procedural solo se usa cuando no existe un GLB válido. La rama de fallback puede hacer que una falla de GLB parezca un cambio repentino de mundo/material en lugar de un error de carga visible.

### C. Render y rendimiento
10. El bucle de render mide delta de motor en `ft` y ajusta resolución/sombras según promedio de frames. No registra un perfil específico del Toqui, percentiles de frametime, cantidad de meshes activas, geometrías, materiales ni memoria de recursos.
11. El ajuste dinámico puede apagar sombras o bajar resolución, pero no explica cuál subsistema causa los picos. No existe en la prueba de humo actual una línea base de tiempo de carga, recursos descargados, mallas GLB ni duración de preparación.
12. La prueba Playwright ya ejecuta el flujo de selección del Valle del Toqui, espera 14 s y captura tres momentos adicionales separados por 20 s. Sin embargo, solo falla por errores JS, CSP o respuestas HTTP >=400; no exige GLB correcto, ausencia de fallback, tiempos máximos ni continuidad de los elementos reportados.

## Línea base disponible / límites
- `assets/tracks/toqui.json` contiene un trazado muestreado, con índices declarados para túnel, costillas y puente. Se conserva como fuente de coordenadas; no se altera en esta tarea.
- El workflow `Pruebas` ejecuta lint, tests del servidor y Playwright/Smoke y sube tres capturas. Esto permite reproducir la carrera en CI, pero usa Chromium/SwiftShader; **no equivale a medir la CPU/GPU ni memoria del teléfono Vivo**.
- No se declara un peso real del GLB, FPS móvil, memoria CPU/GPU ni tiempo real de carga porque no se obtuvo una medición directa de esos valores en este análisis.
- La inspección de código no sustituye aún una revisión visual de las capturas generadas por una nueva ejecución de CI.

## Prioridad técnica para continuar
- Instrumentar por fase: JSON, descarga GLB, parseo/importación, conversión de materiales, adjunción a escena, readiness/precarga y primer frame estable.
- Hacer que una falla del GLB sea explícita y verificable, no un fallback silencioso.
- Separar el readiness del contenedor Toqui del readiness global de la escena.
- Medir meshes, geometrías, materiales, texturas y frametime antes de optimizar.
- No cambiar todavía coordenadas, físicas, materiales, assets ni los otros mundos.

## Resultado de la tarea 1
**Diagnóstico estático inicial completado; ejecución instrumentada pendiente.** No se afirma que los errores visuales estén corregidos. La siguiente iteración de esta misma tarea debe añadir telemetría verificable a la prueba de carrera y revisar el artefacto de capturas antes de marcar 1/7 como completo.
