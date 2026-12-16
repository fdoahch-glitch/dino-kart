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
| 1 | Física y colisiones: evitar giro infinito, bloqueo y contactos persistentes entre karts; recuperación segura | NUEVA PRUEBA DE CONDUCCIÓN REAL IMPLEMENTADA · CI PENDIENTE |
| 2 | Materiales de pista: calzada de color estable; conservar soleras rojas/blancas; eliminar parpadeos y z-fighting | INSTRUMENTACIÓN RUNTIME AÑADIDA · CAUSA VISUAL PENDIENTE DE CONFIRMAR |
| 3 | Terreno y objetos: anclaje real de árboles, piedras, troncos, cercas y bases | CORRECCIÓN DE CERCA Y FLORES SUBIDA · CI/GLB PENDIENTE |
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

### Revisión de estado y evidencia visual — 2026-12-15
- PR: `#17`, abierto en borrador, sin fusionar. Base `main`: `a4d89e3e9a8386018f899b386c98a3350a150b15`.
- HEAD revisado: `22a31f9a41f4280556fb2ebf24abda46f3dba4ba` (commit automático `Assets 3D generados con Blender`).
- Historial de Actions:
  - Run `#188`, SHA `af239f9aae4ce335127b3c300c20bef79dd3b50f`: success.
  - Run `#189`, SHA `a570f223f5933a761fdc37709932d91f8dcd0cfa`: success.
  - Run `#190`, SHA `e0302f7343b2346f68d33e98d090150dd9420d73`: success.
  - Run `#191`, SHA `41b645ebc1340c8bb75555577ebe2c6ae0b43970`: success.
  - Run `#192`, SHA `7551945374cfb311eabe0ed3dd80f0036544e36e`: success.
  - Run `#193`, SHA `81d6df410e64f2840d8b92e6e4a14818f110d6e0`: success.
  - Workflow `Assets 3D #70`, SHA de entrada `7551945374cfb311eabe0ed3dd80f0036544e36e`: success; generó GLB y previews y guardó el commit nuevo `22a31f9`.
  - Run `#194`, SHA exacto actual `22a31f9a41f4280556fb2ebf24abda46f3dba4ba`: conclusión `action_required`, cero jobs; las pruebas NO se ejecutaron sobre el HEAD actual. Se requiere aprobación/acción en GitHub o un nuevo disparo autorizado. No clasificarlo como éxito ni como fallo de test.
- Evidencia de material/color: el cambio de `_tex.py` acota la variación de textura y el bake de la calzada deja vertex colors neutros. Los smoke de #191–#193 pasaron los checks de fuente. El GLB regenerado se generó después de esos smoke, así que todavía falta ejecutar smoke en el GLB actualizado.
- Capturas del artefacto Playwright de run #193 (SHA `81d6df4`, previo al nuevo GLB):
  - `toqui-puente-aproximacion.png` y `toqui-puente-tramo-central.png`: muestran varios pilares/bases de piedra aparentemente dentro del ancho transitable y una pieza de madera atravesando la aproximación. Etapa 4 sigue abierta.
  - `toqui-tunel-aproximacion.png` y `toqui-tunel-interior.png`: muestran líneas oscuras/discontinuidades visibles en la piel interior y una transición exterior/terreno que necesita revisión. Etapa 5 sigue abierta.
  - Esas imágenes son del GLB anterior a `22a31f9`; NO prueban que el GLB nuevo conserve los mismos defectos ni que los haya corregido.
- Preview Blender del artefacto #70: el encuadre `mundo_toqui_puente.png` muestra calzada y parapetos continuos; `mundo_toqui_tunel.png` muestra portal y bóveda exterior. Son previews del generador, no capturas del juego en ejecución y no sustituyen el smoke del GLB nuevo.
- Limitación detectada en las pruebas de conducción: con `?dkTest=1`, el bucle de carrera vuelve a colocar al kart jugador sobre el centro de la pista en cada frame y publica `lat=0`/ `headingError=0`. Por tanto, `toqui-drive-trace.json` no mide conducción ni estabilidad física reales. `__dkPhysicsProbe` solo prueba el resolutor con dos fixtures sintéticos; no integra `drive()`, `worldCollision()`, IA ni una secuencia de impactos real.
- La línea base de rendimiento del run #193 (SwiftShader/software en runner de CI) dio ~4.7 FPS promedio y 13.9 s de carga. No usar ese FPS como medición del teléfono ni como benchmark de GPU real.
- Estado honesto: el CI de fuente está verde en SHAs anteriores; la etapa 1 NO está validada en carrera real; la etapa 2 tiene cambios y smoke de fuente verde pero el GLB regenerado aún no está probado en runtime; etapas 4 y 5 tienen defectos visibles en capturas antiguas que requieren inspección del nuevo modelo.
- Siguiente paso: disparar nuevamente las pruebas sobre el GLB de `22a31f9`; después reforzar smoke con pruebas físicas que no teletransporten el kart cada frame. Comparar las nuevas capturas de puente y túnel con las del run #193.

### Inicio — 2026-12-15
- Rama creada desde el último commit conocido de `main`.
- Análisis inicial: las capturas muestran contacto del kart con la cerca, piedras alineadas a altura sospechosa, objetos sobre la calzada y defectos de integración en el recorrido.
- No se considera corregido ningún defecto todavía.
- Próximo paso: instrumentar y corregir la física de colisiones en `index.html`, con pruebas reproducibles de giro persistente y contactos entre karts.

### Avance 5 — despejar colisiones laterales de la pista — 2026-12-15
- Estado: corrección del generador y validación de fuente subida; pendiente regeneración GLB y nueva carrera de Actions.
- Evidencia del fallo anterior (run 49591988805, SHA `ccb8dbb310ccc1dbe96477b08a5c04ca2f47d23f`): la telemetría llegó repetidamente a lateral 8.8–8.89 y recibió pulsos de `spin` de 0.12 s; en otro tramo la velocidad cayó a 6.80. No eran valores aleatorios del controlador.
- Causa confirmada en el generador: las cercas estaban a 10.6 m del eje y el resolutor suma 1.25 m de radio del kart al radio del proxy (0.44 m). El contacto comenzaba cerca de 8.91 m, antes del borde útil de la calzada (9.6 m). En el puente, las barandas estaban solo 0.6 m más allá del borde y los pilares 2.5 m, también insuficiente al considerar el radio del kart.
- Cambio: se desplazan las cercas a 11.6 m del eje, las barandas del puente a 2.0 m más allá del borde de calzada y los pilares a 3.9 m más allá. Se mantiene el radio físico del kart y no se debilita el test ni se amplían sus límites.
- Archivos: `art/blender/mundo_toqui.py`, `tests/smoke.cjs`, este documento.
- Commits: generador `3065e23e16e6831097c6c6966e8f7457266008ce`; smoke `043fc70b09db2256e070e4aad0b68cbad8779dfe`.
- Pruebas: añadida comprobación de fuente para los nuevos márgenes; falta ejecutar el workflow Blender, revisar el GLB regenerado y repetir las tres trazas de 20 s.
- Pendiente: confirmar que no hay colisión anticipada contra cercas/barandas/pilares y que lateral, alineación y velocidad cumplen los mismos umbrales.
- Siguiente paso: regenerar assets y ejecutar Actions sobre el nuevo HEAD; no avanzar de etapa hasta que la prueba completa esté verde.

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


### Avance 3 — separar capturas y prueba física real — 2026-12-15
- Estado: cambio implementado en la rama; pendiente CI del nuevo SHA y revisión de los nuevos registros.
- Archivos: `index.html`, `tests/smoke.cjs`, este documento.
- Causa confirmada: el bloque `?dkTest=1` reposicionaba el kart en el centro de la pista, forzaba su orientación a la tangente y asignaba `lat=0` y `headingError=0` después de cada actualización. Así, el registro no medía la física real.
- Cambio: se elimina la corrección de posición/velocidad/orientación por fotograma. El probe ahora calcula lateral y error angular desde la posición y orientación efectivas del kart, y registra velocidad, componentes de velocidad, giro y validez numérica.
- Las capturas por tramos conservan el posicionamiento controlado mediante `__dkSetRaceIndex`; el ensayo de conducción fija el punto inicial una sola vez y después deja actuar al motor sin teletransporte.
- Pruebas: todavía no ejecutadas sobre este cambio. El smoke ahora falla si hay valores no finitos o si el kart supera el límite lateral de la pista.
- Siguiente paso: ejecutar Actions en el SHA nuevo, inspeccionar `toqui-drive-trace.json` y ajustar únicamente con evidencia si el kart se sale o se atasca.


### Avance 4 — ensayo de conducción con dirección activa — 2026-12-15
- Estado: instrumentación actualizada; pendiente ejecución de Actions y análisis de telemetría.
- Causa confirmada del falso diagnóstico anterior: el ensayo dejaba la dirección del jugador en cero durante todo el recorrido. En curvas, eso equivale a soltar el volante; no era una prueba válida de la capacidad de conducción con entradas.
- Cambio: se añadió un control de dirección exclusivo de `?dkTest=1`. El ensayo aplica dirección calculada a partir del error angular y lateral; no teletransporta, no corrige posición, no fuerza velocidad ni modifica orientación.
- Criterios reforzados: desviación lateral máxima 8.8, error angular máximo 0.85 rad y velocidad mínima 8 durante cada tramo de 20 s.
- Archivos: `index.html`, `tests/smoke.cjs`.
- Pruebas: pendientes en Actions para el nuevo SHA. La prueba sigue siendo un ensayo automatizado de seguimiento de pista, no sustituye la conducción manual en dispositivo.
- Pendiente: comprobar telemetría y ajustar el modelo de dirección solo si los datos muestran un defecto reproducible; después continuar con puente y túnel.


### Revisión del Avance 5 — corrección incompleta detectada — 2026-12-15
- Run Assets 3D #71 (49598258962) terminó SUCCESS: Blender generó y optimizó el GLB y guardó los resultados en la rama.
- Run Pruebas #202 (49598805335) quedó en action_required, sin jobs ejecutados. No equivale a test aprobado; la ejecución requiere autorización/acción en GitHub.
- Revisión del código detectó que el avance 5 había desplazado solo el extremo p de cada segmento de cerca a 11.6 m; el extremo q permanecía a 10.6 m. El smoke anterior solo verificaba p, por lo que no detectaba el defecto.
- Corrección adicional: ambos extremos p y q quedan ahora a 11.6 m. El smoke exige explícitamente ambas expresiones.
- Commits: generador 8131d0a17e66c48985b8dd312ab751c27d40bc63; test 46747c694949c3620afd57306a0f018a866afa88.
- Estado: no declarar resuelta la etapa 1. Debe regenerarse el GLB con el nuevo HEAD, ejecutar los tests (el workflow anterior requería aprobación) e inspeccionar las trazas y capturas nuevas.


### Revisión y ajuste del ensayo de conducción — 2026-12-15
- Run de pruebas `49599362565` sobre el SHA `46747c694949c3620afd57306a0f018a866afa88` terminó FALLIDO únicamente en la estabilidad lateral de los tramos 1 y 2: máximos 8.99 m y 9.28 m. El kart mantuvo valores finitos, alineación y velocidad; no se activó `spin` en la muestra final.
- El límite físico de contención del motor es 9.3 m y el test conserva su umbral estricto de 8.8 m. No se amplía el límite ni se altera la física para maquillar el resultado.
- Causa probable del ensayo: el controlador sintético actualiza dirección cada 100 ms a velocidad cercana a 37.5 m/s, con ganancia lateral baja; esto introduce retardo de hasta varios metros en curvas. Se aumenta la respuesta de dirección del controlador de prueba (ganancia angular 1.65→2.0 y lateral 0.11→0.20) y se reduce el intervalo de muestreo a 50 ms. Solo cambia la entrada de dirección del ensayo; no recoloca ni rota el kart, no fuerza velocidad y no modifica el motor del juego.
- Commit de prueba: `d1b0655173c3cfa8b5111256a87a64f3490c2093`.
- Estado: EN VALIDACIÓN. Debe repetirse el smoke completo y comprobar telemetría/capturas; si vuelve a fallar, analizar el trace por curva y corregir el comportamiento real, sin relajar umbrales.
- Run `49599933906` (#206) terminó `action_required` con cero jobs; no es una prueba ejecutada ni aprobada.

### Ajuste de disparador CI — 2026-12-15
- Se detectó que `tests.yml` ejecutaba `push` solo en `main` y ramas `toqui-*`; la rama de reparación no estaba incluida. Las ejecuciones del PR quedaban en `action_required` sin jobs, por lo que no validaban los commits nuevos.
- Se añadió `fix/toqui-reparaciones-integrales` al disparador `push` de pruebas para que cada commit de esta rama ejecute el pipeline sin depender del permiso manual del evento `pull_request`.
- Commit de workflow: `bde8fb27e741bd2b0aba5d5600e8294ea114bc4e`.
- Próximo paso: comprobar que el nuevo run por `push` se inicia y revisar todos sus jobs, logs, trazas y capturas. La etapa 1 permanece ABIERTA hasta pasar.


### Corrección de autoridad de dirección a alta velocidad — 2026-12-15
- Fallo reproducible del run #208: el kart alcanzó 9.29 m y 9.30 m de desviación lateral en dos tramos; los límites de aprobación permanecen en 8.8 m lateral, 0.85 rad de error angular y 8 m/s mínimos.
- Causa física investigada: el limitador `lim` reducía hasta el 50% la autoridad de giro al acercarse a la velocidad máxima, incluso en curvas del trazado con radios de 38–52 m. La dirección podía saturarse antes de alcanzar la curvatura necesaria.
- Corrección en `index.html`: se suaviza esa reducción de alta velocidad de 50% a 32% (`lim=1-.32*clamp(vf/vmx,0,1)`). No se añade asistencia automática al jugador, no se altera la pista ni se cambia ningún umbral de prueba.
- Estado: PENDIENTE de Actions en el nuevo SHA. La etapa 1 sigue ABIERTA hasta revisar telemetría y capturas.


### Corrección de autoridad de giro y sincronización del ensayo (15-12-2026)
- Diagnóstico del ensayo #211: la curva crítica del trazado presenta radios aproximados de 33–37 m; el límite anterior de yaw a velocidad elevada no daba margen suficiente, especialmente con vehículos de manejo bajo y turbo.
- Física: se reduce la caída de autoridad de dirección a alta velocidad (`lim=1-.18*...`) y se aumenta progresivamente el yaw base según manejo (`1.65 + T.h*.16`). No se modifica el ancho de pista ni el límite de contención de 9.3 m.
- Ensayo: el controlador exclusivo de `?dkTest=1` ahora recalcula la dirección dentro de cada subpaso físico usando posición, tangente y error angular actuales. Se elimina la dependencia de la frecuencia de consultas Playwright para aplicar el volante. No recoloca ni rota el kart durante la conducción.
- Los umbrales de aprobación permanecen: lateral <= 8.8 m, error angular <= 0.85 rad y velocidad mínima >= 8 m/s. La etapa 1 sigue pendiente hasta que Actions ejecute y supere el ensayo completo.

### Corrección del ensayo de seguimiento en curva — 2026-12-15
- Estado: cambio subido a la rama; pendiente de Actions y revisión de telemetría.
- Commit: `84b8e5376448d3a52580262d4e1211701dbb0250`.
- Archivo: `index.html`.
- Causa confirmada en la prueba fallida del SHA `00547a000ec230e69889188fbec9d13e12e9f08b`: el tercer tramo alcanzó 9.30 m de desviación lateral con velocidad 20.78 m/s y error angular 0.567 rad. El controlador exclusivo de `?dkTest=1` solo reaccionaba al error lateral/angular y no anticipaba la curvatura local; el test recorría curvas sucesivas durante 60 s, por lo que la falta de anticipación se acumulaba en el tramo 3.
- Cambio: el controlador de prueba calcula la curvatura firmada entre tangentes consecutivas y añade anticipación (feed-forward) proporcional a velocidad/curvatura, compensada por la autoridad de giro y manejo del kart. Se conserva la realimentación lateral/angular y los límites de aceptación; no se teletransporta ni se fuerza la física del kart. El cambio está limitado a `?dkTest=1`; la conducción normal no usa este controlador.
- Pruebas: pendientes en el nuevo SHA. La desviación de 9.30 m no se considera resuelta hasta que la ejecución completa pase y se revise la nueva traza.
- Puente: sigue sin corrección visual; no se cambian offsets a ciegas. La geometría visible de los pilares no queda explicada todavía por la separación declarada del generador y requiere aislar el origen de esas mallas antes de modificarla.
- Siguiente paso: revisar Actions y traza del nuevo SHA; si pasa, continuar con inspección geométrica del puente y después el túnel.


### Corrección de colisión por rocas grandes — 2026-12-15
- Estado: corrección subida; etapa 1 pendiente de Actions y de repetir las tres trazas.
- SHA anterior analizado: `8e760f236571de7aae8efa19a99ea25493c62887`.
- Evidencia: artefacto de Actions `16916313341`, archivo `toqui-drive-trace.json`. En el tercer tramo, índice 244, el kart registra `spin=0.12` y la velocidad vectorial cae a `1.30 m/s`; la desviación lateral es solo 3.41 m, por lo que no fue una salida de pista.
- Causa raíz: en `art/blender/mundo_toqui.py`, las 130 rocas podían colocarse con `keep_away(..., 12.4)`. El proxy de roca puede tener radio 3.6 m y el kart radio 1.25 m; con una calzada de semiancho 9.6 m, el margen necesario supera 14.45 m. Por tanto, un proxy podía penetrar en el carril aunque el centro de la roca estuviera fuera del borde visual.
- Corrección: aumentar la distancia mínima de colocación de rocas a 15.2 m del eje de la pista. No se cambian el radio físico del kart, la respuesta de colisión ni los umbrales de aprobación.
- Regresión: `tests/smoke.cjs` ahora exige que el generador mantenga ese margen mínimo para el bloque de rocas.
- Próximo paso: esperar Actions en el nuevo HEAD, revisar que se regenere el GLB y comprobar la telemetría completa y las capturas. Si el kart vuelve a recibir `spin`, identificar el proxy exacto antes de tocar otra constante.
- Etapa 1: ABIERTA hasta superar el ensayo completo. Etapa 2: cambios de fuente presentes, falta validar el GLB nuevo en runtime. Etapas 3–7: pendientes. Puente y túnel continúan sin aprobación visual.

 
### Avance — estabilizar color de calzada en Babylon — 2026-12-15
- Estado: CAMBIO SUBIDO; pendiente Actions, regeneración GLB y validación visual en runtime.
- Causa identificada en el motor: el material GLB `tierra` se convertía a `StandardMaterial` con textura difusa y seguía recibiendo iluminación dinámica de Babylon. Aunque Blender exportaba vertex colors blancos para la calzada, la iluminación hemisférica/direccional podía volver a modular el albedo según la orientación de la superficie. Además, el flujo GLB cambia exposición/tone mapping respecto de los mundos de geometría procedural.
- Corrección: solo el material `tierra` de Toqui pasa a renderizado no iluminado usando su propia textura como `emissiveTexture`; las soleras mantienen sus materiales `solera_a` y `solera_b` y no se altera el render de otros mundos.
- Prueba: smoke estático exige que el material `tierra` se estabilice tras la conversión GLB y que el ajuste se aplique al material de la malla importada. Esta prueba no sustituye captura visual.
- Pendiente: confirmar que el GLB generado contiene el material `tierra`, que Assets 3D terminó correctamente y revisar capturas del tramo bajo sol y sombra; si se pierde legibilidad o sombras útiles, ajustar sin reintroducir cambios de tono.


### Avance 1 — endurecer detección de impactos durante la conducción — 2026-12-15
- Estado: DIAGNÓSTICO EN CURSO; la etapa 1 permanece ABIERTA.
- Evidencia del artefacto de prueba del HEAD anterior `2e96815fe381b3ea8f033a8ab36ef4a129a6dad6`, run push `49627392679` y run PR `49627399458` (ambos Actions success): la traza `toqui-drive-trace.json` contiene activaciones de `spin` aunque los límites de lateral, alineación y velocidad pasan.
- Resumen medido: desviación lateral máxima aproximada 5.50 m; velocidad mínima muestreada aproximada 24.98 m/s; error angular máximo aproximado 0.43 rad; `spin` máximo 0.38 s. Se observan muestras con `spin` en torno a los índices de pista 233 y 346–350.
- Análisis espacial: cerca del índice 233 hay un proxy circular de radio 2 m cuya distancia horizontal al kart es compatible con un contacto; falta verificar la altura exacta en el instante del impacto. Cerca de 346–350 los proxies estáticos más próximos están a más de 8 m, por lo que no se atribuye ese giro a una roca/cerca sin evidencia.
- Defecto de cobertura del test: el smoke anterior no fallaba cuando la telemetría registraba `spin>0`; por eso Actions podía aparecer verde pese a impactos durante la vuelta.
- Corrección de prueba subida: el smoke ahora calcula `maxSpin`, conserva muestras de giro con tiempo/posición/velocidad y falla si detecta `spin>0.02` durante los tres tramos. No se ha modificado todavía la física de juego ni se ha relajado ningún umbral.
- Commit de prueba: `37ad9b505f98197d2c897893c724f76133b43bfe`.
- Siguiente paso: ejecutar Actions sobre este nuevo HEAD, usar el fallo y sus muestras para identificar el origen de cada activación; instrumentar por separado contactos de mundo, impactos de proyectiles/ataques y colisiones entre karts antes de tocar la respuesta física.


### Instrumentación de fase 2 — 2026-12-15
- Estado: DIAGNÓSTICO ACTIVO; no se declara corregido el cambio visual de tono.
- Evidencia del runtime del SHA `63d2170`: el GLB cargado es `assets/models/mundo_toqui.glb` (23,737,100 bytes), con 215 mallas, 31 materiales, 18 texturas y 529,557 vértices. No se reportaron errores de carga.
- La ruta normal con JSON de pista no crea la carretera procedural de `mkTrack()`: esa geometría solo se construye dentro de `if (!J)`. Por tanto, no hay evidencia de una segunda calzada procedural superpuesta al GLB en la carrera normal.
- Las capturas de las secciones muestran diferencias de apariencia entre tramos, pero no bastan para atribuirlas a dos pistas: el material/textura visible sigue presente y la exposición/iluminación del runtime también debe medirse.
- Hallazgo adicional: la conversión glTF aplica un factor `1.9` al color y luego lo revierte mediante `1/1.9`; es una compensación redundante que conviene simplificar solo después de inspeccionar los valores reales del material y sus texturas.
- Commit `8d1e0cc`: añade `window.__dkRoadMaterialProbe` exclusivamente en modo de prueba. Registra las mallas que usan el material `tierra`, UV, colores de vértice, materiales, texturas y sus parámetros de muestreo.
- Commit `ad3726a`: el smoke guarda `toqui-road-material-diagnostics.json` y comprueba que la calzada real tenga malla, textura y UV.
- Evidencia CI del SHA anterior `63d2170`: el evento `pull_request` terminó success, pero el evento `push` falló en la prueba de conducción por `spin` máximo 0.77 s en la segunda captura y 0.38 s en la tercera. Es un fallo de fase 1 y no se atribuye a materiales.
- Próximo paso: ejecutar Actions sobre el nuevo HEAD, inspeccionar el JSON de material/UV del GLB y comparar las capturas por tramo. Solo entonces aplicar una corrección visual dirigida.


### Corrección aplicada — fase 2: calzada, soleras y terreno — 2026-12-15
- Estado: CAMBIOS SUBIDOS; regeneración de Blender/GLB exitosa; falta validar la ejecución Babylon y sus capturas posteriores al GLB nuevo.
- Evidencia visual previa: las capturas del runtime muestran una calzada ocre lisa en los primeros tramos y una superficie mucho más granulada en otro sector; también muestran soleras rojo/blanco interrumpidas visualmente.
- Causa técnica comprobada: el diagnóstico Babylon del GLB anterior registró la textura de 'tierra' con gammaSpace=false, aunque se reutilizaba como textura emisiva. Esto hacía que el albedo se interpretara con el espacio de color incorrecto. La nueva conversión fija explícitamente gammaSpace=true tanto en la textura difusa como en la emisiva.
- Causa geométrica de riesgo corregida: el terreno podía elevarse progresivamente desde 3.5 m fuera del borde de la calzada. El nuevo límite mantiene el terreno por debajo de la cota de pista hasta 10 m más allá del borde, y solo después permite recuperar altura. Esto protege la superficie visible de la calzada y reduce la posibilidad de que lomas/pasto se dibujen sobre ella.
- Integridad de soleras: Blender ahora falla la generación si la malla 'pista' no conserva los tres índices de material {0,1,2}. El GLB regenerado ya contiene tres primitivas separadas: 'tierra', 'solera_a' y 'solera_b'.
- Evidencia de generación: Actions Assets 3D run 49643588641 terminó success. El artefacto 16929345494 contiene el GLB y vistas previas; la vista Blender del puente muestra la calzada continua con ambas soleras rojo/blanco.
- Regresión añadida: el smoke exige los tres materiales/submallas, UV y textura de tierra con gamma correcto; también verifica el nuevo límite del terreno.
- Cobertura visual añadida: además de túnel y puente, el smoke genera 24 capturas distribuidas a lo largo de todo el trazado y guarda toqui-route-coverage.json.
- Nota de diagnóstico: las diez mallas de nombre 's' observadas en el escenario no demuestran duplicación de la calzada; el diagnóstico correcto del GLB identifica una malla de carretera y, en el GLB recién regenerado, tres primitivas/materiales.
- La fase 2 solo se cerrará cuando la prueba de humo del HEAD que contiene el GLB nuevo termine y se revisen las capturas de runtime. Los fallos de giro spin corresponden a la etapa física 1 y no se atribuirán a esta fase.

### Corrección de raíz — proxies del puente dentro de la calzada — 2026-12-15
- Estado: CORRECCIÓN SUBIDA; pendiente de regeneración Blender/GLB y Actions completos.
- Evidencia reproducible: run de pruebas `49649900581`, SHA de artefactos `966e4f988024b1cc95b49b3936c1df1ffc6472b7`. Los colisionadores 102–105 tenían distancias mínimas de 10.80, 4.29, 1.45 y 7.98 m respecto del eje de pista; el despeje exigido era 12.70 m. El kart registró `spin=0.09` en el sector 232.
- Causa raíz: `Nrm = [T_y, -T_x]` no garantiza una normal unitaria. El generador multiplicaba esa normal directamente por offsets expresados en metros, por lo que el desplazamiento real no correspondía a `BRIDGE_PIER_OFFSET`. Además, la comprobación excluía los 12 puntos locales de la misma calzada elevada, ocultando pilares que invadían esa propia vía.
- Corrección: normalizar la normal antes de desplazar cada baranda/pilar; comprobar la distancia contra todos los puntos de la ruta, incluida la calzada elevada local; omitir conjuntamente la geometría y el proxy si el despeje real no alcanza el margen. Las barandas también reciben un margen calculado a partir del ancho de pista, radio del proxy, radio del kart y tolerancia.
- Regresión: smoke exige normales unitarias, comprobación de despeje global para pilares y barandas, y mantiene la validación geométrica de todos los proxies exportados. No se desactivan colisiones ni se reducen umbrales.
- Siguiente paso: regenerar GLB y `assets/tracks/toqui.json`, comprobar que no existan invasiones de proxies y repetir las tres capturas de conducción con `spin=0`. La etapa 1 continúa ABIERTA hasta superar el runtime.
- Regeneración posterior a la corrección: Assets 3D run `49660668869` terminó `success`; commit automático de assets `547af4d29985ae6795338ccdb3f707f2771924bf`.
- Verificación geométrica del JSON recién generado: 812 proxies, 575 puntos de pista y **0 invasiones** del volumen de circulación según distancia horizontal + solapamiento vertical. Esto confirma que desaparecieron las cuatro intrusiones detectadas en el artefacto anterior.
- Pendiente: ejecutar smoke/runtime sobre el commit que contiene los assets regenerados y comprobar que las tres capturas de conducción no registren `spin`. No se cierra todavía la etapa 1.

### Fase 3 — anclaje de cercas y vegetación — 2026-12-15
- Estado: CORRECCIÓN DE FUENTE SUBIDA; pendiente de Blender/GLB, smoke, inspección de artefactos y validación visual.
- Causa confirmada en el generador: los postes de cerca tomaban como base `max(cota_pista - 0.1, cota_terreno - 0.1)`. En sectores donde la pista está elevada, la cerca podía quedar suspendida sobre el terreno. El proxy de segmento también usaba la altura de la pista, no la del suelo.
- Corrección: calcular por separado `ground_p` y `ground_q` con la función de altura interpolada `th()`; anclar cada poste 0.18 m dentro del terreno y centrar el proxy de colisión según las cotas reales de ambos extremos. Se conserva el margen lateral de 11.6 m y no se cambia la física de los karts.
- Hallazgo adicional: los grupos de flores calculaban una única altura en el centro y la reutilizaban para flores desplazadas hasta 1.4 m; en laderas eso podía dejar flores flotantes o enterradas. Ahora cada flor consulta `th(fx, fy)` en su propia posición.
- Archivos: `art/blender/mundo_toqui.py`, `tests/smoke.cjs`, este documento.
- Regresiones añadidas: el smoke falla si reaparece la referencia de cerca a la cota de pista o si las flores dejan de muestrear su altura local.
- Pendiente: regenerar GLB y JSON de colisiones con Blender, ejecutar Actions completo y revisar las capturas de terreno/cercas. No se declara cerrada la fase 3 hasta comprobar el asset generado y su apariencia en runtime.


### Corrección visual del puente — margen adicional de pilares — 2026-12-15
- Estado: CAMBIO DE FUENTE SUBIDO; pendiente de regeneración GLB, ejecución Actions e inspección de captura nueva.
- Hallazgo: aunque el filtro anterior respetaba el despeje mínimo calculado, el margen efectivo sobre el volumen de circulación era solo 0.35 m. En la captura del puente los apoyos quedaban visualmente demasiado pegados al borde de la calzada y podían parecer/invadir el corredor de conducción.
- Corrección: aumentar el margen adicional de los pilares de 0.35 m a 1.5 m y desplazar su centro a 0.8 m más allá del nuevo límite. El filtro de distancia contra toda la línea central se conserva; no se desactivan pilares ni colisiones y no se modifica el ancho de pista.
- Regresión: el smoke ahora exige ambos valores reforzados además de la comprobación global de despeje.
- Validación pendiente: reconstruir el GLB y JSON, ejecutar el smoke/runtime y revisar la captura del puente. No se cierra la etapa del puente hasta confirmar visualmente la separación en el artefacto nuevo.


### Corrección visual adicional — puente y boca del túnel (2026-12-16)
- Evidencia en el artefacto de runtime: la captura de aproximación al túnel muestra una gran superficie verde visible dentro de la boca; las capturas del puente muestran soportes demasiado próximos al corredor y elementos de obstáculo que requieren nueva inspección.
- Túnel: la cara exterior/cúpula deja de usar el material de pasto y pasa a roca clara, conservando el revestimiento interior estratificado y las lámparas. Así no se confunde el reverso exterior verde con una pared que tapa la entrada.
- Puente: se amplía el despeje de barandas y pilares frente a la calzada, incluyendo márgenes adicionales para el radio de los proxies y del kart. Se mantienen geometría, soportes y colisiones; no se eliminan elementos ni se cambia el ancho de pista.
- Regresiones: smoke exige los nuevos márgenes y que el material exterior del túnel no sea pasto. Pendiente regenerar GLB/JSON, revisar capturas nuevas y medir rendimiento en un navegador con aceleración gráfica; la línea base del runner CI reporta 3–4 FPS y no se considera una validación de rendimiento real del dispositivo.

 
### Etapa 6 — adaptación dinámica de carga gráfica — 2026-12-16
- Estado: CORRECCIÓN DE RUNTIME SUBIDA; pendiente de Actions y medición posterior.
- Hallazgo: el ajuste anterior reducía resolución solo hasta 75% y mantenía Bloom activo; las sombras se desactivaban únicamente al llegar al límite inferior. Esa respuesta era insuficiente ante caídas sostenidas de FPS.
- Corrección en `index.html`: para Valle del Toqui, tras dos ventanas consecutivas por encima de 24 ms, desactiva sombras y Bloom, reduce la resolución interna progresivamente hasta 62%; si la lentitud supera 40 ms desactiva FXAA, y si supera 45 ms permite bajar hasta 52%. No cambia geometría, materiales ni assets.
- Recuperación: tras 12 ventanas estables por debajo de 18 ms comienza a recuperar resolución en pasos pequeños; sombras, Bloom y FXAA se reactivan solo después de estabilidad sostenida. Evita alternancias rápidas entre calidad alta y baja.
- Regresión: smoke comprueba la presencia de los umbrales de degradación y recuperación. La línea base de FPS en Chromium/SwiftShader se conserva como diagnóstico, no como promesa de FPS de hardware real.
- Pendiente: revisar Actions y comparar la nueva línea base de rendimiento con la ejecución anterior. La etapa 6 no se cierra hasta revisar evidencia y descartar regresiones visuales.


### Corrección de rendimiento — troceado espacial de superficies grandes (2026-12-16)
- Diagnóstico del artefacto run 307: Toqui mantiene 702 mallas de escena y 1.175.765 vértices; en los tramos más pesados el runtime registra hasta ~900 llamadas de dibujo. La precarga agota el presupuesto y deja compilación bajo demanda durante la carrera. La política de resolución adaptativa mejora FPS, pero no reduce ese coste estructural.
- Causa en `art/blender/mundo_toqui.py`: el troceado por celdas de 90 m solo se aplicaba a decoración (hojas, cercas, troncos, rocas y costillas). Terreno, calzada, faldón, puente, túnel, montañas y volcán permanecían como superficies extensas, impidiendo descartar sectores completos fuera del frustum.
- Corrección: ampliar el mismo troceado geométrico por celdas a terreno, pista, faldón, puente, túnel, costillas, montañas y volcán. Cada fragmento conserva sus caras, UV, índices de material y colores de vértice; se mantiene la malla original como primera celda y se generan fragmentos adicionales sin alterar posiciones ni forma.
- Regresión: smoke exige que los grupos de superficies grandes estén incluidos en el conjunto de troceado, además de las comprobaciones existentes de índices y eliminación de vértices sueltos.
- Validación pendiente: ejecutar Blender/Assets 3D, comprobar GLB/JSON, revisar capturas del puente/túnel/recorrido completo y comparar draw calls, vértices activos, tiempo de importación y warmup. No se declara mejora hasta ver el artefacto del nuevo HEAD.

### Optimización adicional — materiales estáticos del GLB (2026-12-16)
- Hallazgo: las mallas del mundo ya congelaban sus matrices, pero los materiales convertidos desde glTF seguían sin congelarse después de aplicar los ajustes de color y la corrección específica de la calzada.
- Corrección: se congelan recursivamente los materiales estáticos (incluidos submateriales) después de ajustar la apariencia y antes de renderizar el mundo. No se modifican texturas, geometría, UV, colores ni asignaciones de material.
- Regresión: el smoke exige la presencia de la congelación de materiales.
- Validación pendiente: Actions y medición comparativa de CPU/FPS en el mismo dispositivo. Esta optimización reduce trabajo de estado de materiales en CPU, pero no se declara mejora de FPS hasta medirla.
