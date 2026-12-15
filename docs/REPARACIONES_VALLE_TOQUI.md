# Reparaciones integrales — Valle del Toqui

Estado: EN CURSO
Rama de trabajo: `fix/toqui-reparaciones-integrales`
Base inicial: `a4d89e3e9a8386018f899b386c98a3350a150b15`
Destino: NO fusionar a main sin autorización expresa.
Producción: NO publicar desde esta rama.

## Objetivo
Corregir los defectos reportados en las capturas reales del juego: karts que chocan y quedan girando, pista que cambia de color, objetos que aparecen/desaparecen, vegetación y piedras flotantes, bases visibles, puente y túnel mal integrados.

## Reglas de trabajo
1. Trabajar únicamente en esta rama.
2. Un commit por avance verificable, con mensaje descriptivo.
3. Actualizar este documento en cada commit: estado, archivos tocados, pruebas ejecutadas, resultado y siguiente paso.
4. No declarar resuelto un bug por tener Actions verdes solamente.
5. No alterar otros mundos ni la interfaz salvo que sea imprescindible y esté justificado.
6. No fusionar ni publicar en producción.
7. La vista previa de prueba, si se implementa, debe ser independiente de producción.

## Plan de siete etapas

| Etapa | Alcance | Estado |
|---|---|---|
| 1 | Física y colisiones: evitar giro infinito, bloqueo y contactos persistentes entre karts; recuperación segura | CI APROBADO · PRUEBA EN DISPOSITIVO PENDIENTE |
| 2 | Materiales de pista: calzada de color estable; conservar soleras rojas/blancas; eliminar parpadeos y z-fighting | EN VALIDACIÓN |
| 3 | Terreno y objetos: anclaje real de árboles, piedras, troncos, cercas y bases | PENDIENTE |
| 4 | Puente: geometría, apoyos, barandas, límites y relación con la calzada | PENDIENTE |
| 5 | Túnel: bocas, malla interior/exterior, orientación, cobertura del cerro y continuidad | PENDIENTE |
| 6 | Visibilidad y streaming: impedir pop-in/pop-out, culling incorrecto y desaparición de elementos | PENDIENTE |
| 7 | Validación integral: pruebas prolongadas multi-kart, capturas automatizadas, smoke, rendimiento y build de vista previa | PENDIENTE |

## Diagnóstico inicial basado en el código
- `index.html`: `worldCollision(k)` desplaza el kart y gestiona `k.spin`; los contactos repetidos pueden reactivar el giro. Mientras `spin` está activo, el control normal queda limitado.
- Los contactos entre karts no tienen todavía evidencia suficiente de una resolución física estable y simétrica.
- `art/blender/mundo_toqui.py`: la validación de pendiente y el cálculo interpolado de altura no comparten necesariamente el mismo punto de muestreo; puede dejar objetos suspendidos o enterrados.
- La calzada y las soleras tienen materiales separados; la alternancia rojo/blanco de las soleras debe conservarse y no contaminar la superficie de tierra.
- El smoke actual no demuestra estabilidad ante contactos prolongados ni apoyo físico de cada objeto.

## Registro de avances

### Avance 1 — física de karts — 2026-12-15
- Estado: EN VALIDACIÓN; no declarar resuelto hasta pasar Actions y revisar evidencia.
- Commit de motor: `6ae33751a6cd45f1bc12dd721f6b20fd003f846c`.
- Commit de prueba: `2595f0b1e34ef6dc522ccc1d422d505cee7aa628`.
- Archivos: `index.html`, `tests/smoke.cjs`.
- Causa abordada: `worldCollision(k)` asignaba `spin` en cada frame de solapamiento, incluso cuando el kart ya se separaba; además el contacto exacto entre dos karts se ignoraba cuando la distancia era prácticamente cero.
- Cambio: el impacto contra proxies solo activa un giro breve cuando existe velocidad entrante, con enfriamiento por kart; la resolución entre karts ahora trata el solapamiento exacto y aplica corrección posicional e impulso solo si se están acercando.
- Reinicio de carrera y respawn limpian el enfriamiento y la rotación visual acumulada.
- Prueba añadida: probe de dos karts exactamente superpuestos, repetido 120 veces; debe terminar finito y con separación mínima.
- Pruebas ejecutadas: pendientes de GitHub Actions en esta rama.
- Evidencia visual/dispositivo: pendiente; no se declara validado en teléfono.
- Próximo paso: revisar Actions y logs; corregir cualquier fallo antes de pasar a etapa 2.

### Revisión y corrección de CI — 2026-12-15
- SHA revisado: `f007d8f670dd84ad95cd913ad89d7316866bc1a0`.
- Run #186: FALLÓ en `Prueba de humo (carrera Valle del Toqui y capturas)`; lint, tests de servidor y Playwright finalizaron correctamente.
- Error exacto: `TypeError: Cannot read properties of undefined (reading 'n')` en `KW`, invocada por `resolveKartPair` desde `__dkPhysicsProbe`; el fixture de prueba no incluía `P.n`.
- Segundo defecto detectado en la revisión: el algoritmo reemplazaba la distancia cero por 1 para calcular la normal y reutilizaba ese valor para calcular la penetración, dejando separación residual insuficiente.
- Corrección subida en dos commits: `85d6524d012810cc0c3b5b3e379dac3c9dbba702` añade los datos de dinosaurio al fixture y conserva la distancia geométrica original; `7826e4354856197d6bd1f122cfb94b1c0c59b755` completa la corrección posicional para eliminar el solapamiento residual.
- Estado de la etapa 1: EN VALIDACIÓN. Se espera el nuevo Actions del HEAD actualizado; no está certificada ni probada en teléfono.
- Siguiente paso: comprobar el nuevo run exacto, inspeccionar cualquier fallo y volver a corregir antes de iniciar la etapa 2.

### Avance 2 — color y materiales de la calzada — 2026-12-15
- Estado: EN VALIDACIÓN; falta ejecutar Actions en el HEAD actualizado, regenerar GLB y revisar las capturas de la pista.
- Archivos modificados: `art/blender/_tex.py`, `art/blender/mundo_toqui.py`, `tests/smoke.cjs`, `.github/workflows/assets.yml`.
- Causa técnica abordada: la textura `dirt_road` contenía variación cromática amplia, surcos, bordes y huellas; además, el generador horneaba iluminación/tinte en los vertex colors de la calzada y aplicaba un multiplicador 1.22. Esa doble contribución podía producir cambios de tono visibles al combinarse con la iluminación del juego.
- Cambio: textura de tierra ocre con variación acotada y grano fino; vertex colors neutros (blanco) solo en la malla de calzada para que el color provenga de su albedo; se conserva la asignación exclusiva de soleras rojas/blancas en las bandas 1 y 8.
- CI: se amplió el disparador de Assets 3D para incluir esta rama; sin ello, el GLB no se regeneraría al cambiar los scripts en esta rama.
- Pruebas añadidas: smoke comprueba la textura base uniforme, vertex colors neutros y conservación de las dos bandas de solera.
- Regeneración GLB/capturas: pendiente de workflow Blender.
- Validación visual: pendiente; no se declara eliminado el z-fighting ni el cambio de color hasta inspeccionar los assets generados.
- Siguiente paso: revisar Actions del HEAD, logs del generador Blender, comparar las capturas de calzada y corregir cualquier artefacto antes de aprobar etapa 2.

### Inicio — 2026-12-15
- Rama creada desde el último commit conocido de `main`.
- Análisis inicial: las capturas muestran contacto del kart con la cerca, piedras alineadas a altura sospechosa, objetos sobre la calzada y defectos de integración en el recorrido.
- No se considera corregido ningún defecto todavía.
- Próximo paso: instrumentar y corregir la física de colisiones en `index.html`, con pruebas reproducibles de giro persistente y contactos entre karts.

## Plantilla obligatoria para cada actualización
- Fecha:
- Etapa:
- Estado:
- Commit:
- Archivos modificados:
- Causa confirmada:
- Cambio realizado:
- Pruebas ejecutadas:
- Resultado de Actions:
- Evidencia visual:
- Pendiente:
- Siguiente paso:
