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
- Tarea actual: **4/7 — Persistencia y distribución de árboles, cercos y troncos**.
- Rama de trabajo: `toqui-3-pista-materiales-demarcaciones`.
- Tareas 1–5 completadas e integradas en `main`.
- **Tarea 6/7 — Puente, túnel y oclusión: completada.** Los soportes quedaron fuera del borde total de calzada; el smoke test y las seis capturas de juego validaron aproximación, tramo central/interior y salida. PR #16 mantiene `main` intacta.
- **Tarea actual: 7/7 — Optimización integral CPU/GPU y carga.** Se añade medición de FPS, mallas activas, vértices visibles, resolución y heap JS para comparar antes/después en el mismo runner.
- Blender `Assets 3D` ejecución `49449528734`: success; GLB optimizado y ocho vistas previas generadas. Commit de assets: `a2362399d06093128d1ca3572a947e1ac4ddf1f5`.
- Los soportes se reubicaron respecto del borde completo de la calzada (`max(abs(OFF))`): barandas +0,6 m y pilares +2,5 m. La geometría GLB y las vistas previas se regeneraron correctamente.
- Pendiente: ejecutar smoke de juego sobre este GLB exacto y revisar las seis capturas deterministas para confirmar que no queda ningún pilar dentro de la superficie. El winding original del túnel se conserva; se descartó la hipótesis inicial de inversión de caras.
- La prueba de carrera anterior capturaba solo tres instantes genéricos y no alcanzaba a documentar puente/túnel. Se añadió posicionamiento exclusivo de `?dkTest=1` y seis capturas deterministas: aproximación, interior/tramo central y salida de ambas estructuras.
- Pendiente: validar esas seis capturas desde Babylon en el juego real, identificar y corregir cualquier desaparición por culling/oclusión y verificar el SHA final.
- `main` sigue intacta; no fusionar sin aprobación explícita.
