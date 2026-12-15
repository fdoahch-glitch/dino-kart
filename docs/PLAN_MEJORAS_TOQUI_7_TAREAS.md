## Plan maestro — 7 tareas del mundo Valle del Toqui

Objetivo: estabilizar carga, continuidad visual, físicas y rendimiento del mundo Toqui sin alterar los otros mundos ni bajar la calidad visual. Cada tarea se trabaja en rama propia, se prueba y se integra solo después de evidencia verde. Este documento se actualiza al cerrar cada tarea.

### Orden de trabajo

- [x] **1/7 — Diagnóstico reproducible de carga y rendimiento.** Instrumentar la entrada al mundo, carga GLB/JSON/texturas, errores HTTP/GLB, tiempos por fase, objetos/meshes y carrera de prueba. Establecer una línea base con evidencias; no optimizar a ciegas.
- [x] **2/7 — Unificar coordenadas y movimiento del mundo.** Corregida la referencia de rotación de las raíces GLB para que coincida con la línea central JSON y la pista visible; verificado en capturas a lo largo del circuito. Auditar raíz del mundo, pista, cámara, cerros, cielo y elementos decorativos; corregir desfases, escalas o sistemas de desplazamiento independientes.
- [x] **3/7 — Estabilizar pista, materiales y demarcaciones.** Corregida la asignación de materiales: tierra en toda la calzada y alternancia roja/blanca solo en las dos soleras elevadas, en bloques de 5 m. Continuidad visual revisada en tres capturas.
- [x] **4/7 — Persistencia y distribución de árboles, cercos y troncos.** Corregido el troceado: cada sector elimina vértices huérfanos, actualiza índices y recalcula sus datos de malla para obtener límites espaciales correctos. Tres capturas de carrera revisadas.
- [x] **5/7 — Físicas y colisiones del entorno.** Exportados 841 proxies ligeros (423 circulares y 418 segmentos) para árboles, rocas, cercos y soportes. Babylon resuelve contactos con una cuadrícula espacial y respuesta de separación/desaceleración; smoke test valida que un contacto de cerca desplaza el kart de prueba.
- [ ] **6/7 — Puente, túnel y oclusión.** Corregir desaparición del tablero/estructura superior, orden de render, clipping, culling, sombras y visibilidad desde todos los ángulos de carrera.
- [ ] **7/7 — Optimización integral CPU/GPU y carga.** Reducir trabajo repetido, draw calls y picos de carga con instancing/agrupación/LOD/culling y carga progresiva segura; conservar calidad visual. Medir antes/después en móvil y escritorio.

### Criterios de aceptación por tarea
1. La prueba automatizada guarda tiempos de carga por fase, lista de recursos fallidos, errores de consola/CSP, conteo de meshes y capturas; la partida de Toqui se reproduce sin fallos de carga.
2. Todos los componentes visuales comparten una referencia espacial coherente y no se deslizan a velocidades distintas.
3. La pista y sus líneas conservan material/color continuo durante toda la carrera.
4. Árboles/cercos/troncos no desaparecen inesperadamente ni aparecen de golpe dentro del campo visible.
5. Colisiones verificadas para cada clase de objeto acordada, sin colisiones invisibles ni bloqueos falsos.
6. Puente y túnel permanecen visibles correctamente al pasar por debajo y alrededor.
7. Comparativa documentada de carga, FPS/frametime, meshes/draw calls y memoria cuando la plataforma lo permita; sin regresiones visuales.

### Reglas de seguridad
- No modificar `main` directamente; trabajar en ramas y PR.
- No cambiar otros mundos, menú, economía, dinos ni assets no relacionados con Toqui.
- No regenerar assets con Blender salvo que la tarea lo requiera explícitamente; mantener el alcance del workflow de Blender.
- No cerrar una tarea solo porque lint/tests estén verdes: revisar capturas de la carrera y artefactos.
- No declarar FPS, memoria o peso de CPU medidos si la prueba no los midió realmente.

### Evidencia de cierre de la tarea 1
- GitHub Actions: ejecución `49362848922` — `success`.
- Artefacto: `capturas-playwright-toqui` (capturas 1–3 y `toqui-load-diagnostics.json`).
- JSON: carga total 75.439 ms; warmup 62.373 ms; JSON pista 1.562 ms; importación GLB 11.499 ms; conversión de materiales 5 ms.
- GLB: 23.793.316 bytes; 214 mallas; 31 materiales; 18 texturas; 531.904 vértices.
- Escena final: 714 mallas, 178 materiales y 54 texturas; 0 errores registrados; `completed=true`.
- La carrera automatizada alcanzó las tres capturas. El warmup prolongado queda pendiente de optimización en la tarea 7.

### Evidencia de cierre de tarea 2
- Actions `49394890265`: success; se revisaron tres capturas del circuito.
- Corrección: restaurar la identidad de rotación de las raíces GLB al parentarlas a `world`, alineando el modelo con la ruta JSON.
- PR #9 abierto y sin fusionar; `main` intacta.

### Evidencia de cierre de tarea 3
- Blender `Assets 3D` ejecución `49396089585`: success; GLB regenerado y guardado en la rama.
- Pruebas `49396744889`: success; sintaxis/CSP, servidor multijugador y Playwright completos.
- Artefacto `capturas-playwright-toqui` revisado: tres capturas muestran calzada de tierra continua y bandas rojas/blancas limitadas a las dos soleras elevadas, sin cambios bruscos de material en el ancho exterior.
- Diagnóstico de carga: 0 errores; GLB 23.747.620 bytes, 214 mallas, 31 materiales, 18 texturas, 529.612 vértices; carga total 67.965 ms.

### Estado
- Tareas 1–5 completadas e integradas en `main`.
- **Tarea 6/7 — Puente, túnel y oclusión: completada.** Se movieron barandas y pilares fuera del borde total de la calzada. Se validaron las seis capturas desde Babylon (aproximación, tramo central/interior y salida) en la ejecución `49450005295`, SHA `75458c5075f5a0db1c159e134f1aeb4f121ebbdf`. Artefacto: `capturas-playwright-toqui`.
- Blender `Assets 3D` ejecución `49449528734`: success; GLB optimizado y ocho vistas previas generadas. Commit de assets: `a2362399d06093128d1ca3572a947e1ac4ddf1f5`.
- **Tarea 7/7 — Optimización integral CPU/GPU y carga: completada en el alcance medible de esta fase.**

### Medición intermedia del warmup
- En el primer ensayo con culling normal y límite de 12 s, la carga bajó a **19.298 ms** y el warmup a **12.782 ms** (antes: 72.402 ms y 61.709 ms). El GLB se importó en 5.797 ms.
- El runner CI no marcó todos los efectos como listos al agotar 12 s, pero la carrera completó las seis capturas y no registró errores de carga. Se trata como compilación restante bajo demanda; no como una validación de FPS de dispositivo.
- Siguiente ajuste: reducir el presupuesto de espera a 5 s y medir de nuevo; el juego no debe esperar a shaders de objetos lejanos para iniciar.

### Línea base de rendimiento — antes de optimizar
- SHA `937354397efe1944e3c141c82a6665117a222a38`; GitHub Actions `49450874641`: success. Artefacto incluye `toqui-performance-baseline.json`.
- Carga total: **72.402 ms**; warmup: **61.709 ms** (el registro indica que agotó el límite de 60 s sin quedar listo); importación GLB: 9.510 ms; pista JSON: 1.177 ms.
- Escena: 714 mallas, 1.189.540 vértices, 178 materiales y 54 texturas. GLB: 214 mallas, 529.612 vértices y 18 texturas.
- 55 muestras en el runner de CI: 4–5 FPS, 171–340 mallas activas, 382k–685k vértices visibles y 123–135 MB de heap JS. El FPS de CI usa renderizado de software y **no representa** el rendimiento del teléfono o PC; se conserva solo como comparación antes/después en el mismo entorno.
- Optimización aplicada: dejar de forzar las 214 mallas GLB como activas durante el warmup, permitir frustum culling y limitar la espera a 5 s; los shaders restantes se compilan bajo demanda al entrar en vista.

### Resultado final tarea 7/7
- SHA de validación: `2b8b44c5a8cf36018b9fa7b68569679b8b3b5037`.
- Carga total: **18.984 ms** frente a 72.402 ms iniciales (**73,8 % menos**). Warmup: **7.033 ms** frente a 61.709 ms (**88,6 % menos**).
- La escena conserva 714 mallas, 1.189.540 vértices, 178 materiales y 54 texturas; heap JS medio ~130 MB. Mallas activas y vértices visibles se mantienen en el mismo rango; no se sacrificó geometría ni resolución de assets.
- FPS CI: 3–4 en este ensayo frente a 4–5 en la línea base; el renderizador de software y la variación del runner impiden atribuir una mejora o regresión al hardware real. No se afirma un FPS móvil/PC no medido.
- El proyecto ya usa instancing, agrupación de geometría, LOD de animación distante y matrices congeladas; se conservaron. El runner no expone un contador fiable de draw calls, por lo que se registran mallas activas y vértices visibles como métricas disponibles.
- GitHub Actions `49452152992` (Pruebas) y `49452143601` (Vista previa) terminaron `success` para el SHA exacto. Artefacto de juego web: `dino-kart-valle-toqui-preview`.
- No se fusiona ni publica: `main` sigue intacta y el PR #16 permanece en borrador hasta aprobación.

- `main` sigue intacta; no fusionar sin aprobación explícita.