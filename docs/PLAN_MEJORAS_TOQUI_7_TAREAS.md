## Plan maestro — 7 tareas del mundo Valle del Toqui

Objetivo: estabilizar carga, continuidad visual, físicas y rendimiento del mundo Toqui sin alterar los otros mundos ni bajar la calidad visual. Cada tarea se trabaja en rama propia, se prueba y se integra solo después de evidencia verde. Este documento se actualiza al cerrar cada tarea.

### Orden de trabajo

- [x] **1/7 — Diagnóstico reproducible de carga y rendimiento.** Instrumentar la entrada al mundo, carga GLB/JSON/texturas, errores HTTP/GLB, tiempos por fase, objetos/meshes y carrera de prueba. Establecer una línea base con evidencias; no optimizar a ciegas.
- [x] **2/7 — Unificar coordenadas y movimiento del mundo.** Corregida la referencia de rotación de las raíces GLB para que coincida con la línea central JSON y la pista visible; verificado en capturas a lo largo del circuito. Auditar raíz del mundo, pista, cámara, cerros, cielo y elementos decorativos; corregir desfases, escalas o sistemas de desplazamiento independientes.
- [ ] **3/7 — Estabilizar pista, materiales y demarcaciones.** Eliminar cambios bruscos de color/material, discontinuidades de segmentos y parpadeo de líneas blancas/rojas.
- [ ] **4/7 — Persistencia y distribución de árboles, cercos y troncos.** Corregir desapariciones/pop-in y validar distancias de visibilidad, límites, orden de carga y ubicación lateral.
- [ ] **5/7 — Físicas y colisiones del entorno.** Inventariar elementos sin colisión y agregar colisiones eficientes a árboles, rocas, cercos, troncos, pilares y superficies que deban bloquear/interactuar; validar que no invadan la pista.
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

### Estado
- Tarea actual: **2/7 — Unificar coordenadas y movimiento del mundo**.
- Rama de trabajo: `toqui-2-coordenadas-movimiento` (parte del commit probado de la tarea 1).
- PR #8 sigue abierto; no fusionar ni modificar `main` sin aprobación explícita.
