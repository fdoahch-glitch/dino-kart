# Informe de verificación — Valle del Toqui
Fecha: 22 de diciembre de 2026
PR: #33 — Fix Toqui overpass deck and rising track ground intersection
Rama: `fix/toqui-crossing-and-road-underside`
Commit de geometría auditada: `8666672ab700461175b8515eee60b19fbcafaf50`
Workflow: [Pruebas #50936124036](https://github.com/fdoahch-glitch/dino-kart/actions/runs/50936124036)

## Resultado de la prueba automatizada
- Estado del workflow: **success**.
- Carrera Toqui: **Prueba de humo OK: carrera sin errores**.
- Trazado: 746 puntos cargados desde GLB, 0 puntos inválidos, 0 duplicados, segmento máximo 2,513 m y 0 giros bruscos.
- Auditoría del trazado: 0 límites incorrectos; 0 huecos de eje o bordes; 0 muestras de terreno sobre calzada; 0 intrusiones de terreno/cercas; 0 huecos de cercas; 0 faltantes de puente o túnel.
- Auditoría de los seis mundos: los seis cargaron; 0 puntos inválidos o duplicados; 0 terreno sobre calzada; 0 intrusiones; 0 solapamientos; 0 faltantes de bordes, cercas, puente o túnel.

## Revisión de capturas
El artefacto `capturas-playwright-toqui` contiene capturas de 24 sectores del recorrido, además de:
- `toqui-puente-aproximacion.png`
- `toqui-puente-tramo-central.png`
- `toqui-puente-salida.png`
- `toqui-tunel-aproximacion.png`
- `toqui-tunel-interior.png`
- `toqui-tunel-salida.png`

En las capturas se distingue el tablero elevado, el recorrido inferior, la continuidad de la calzada y el interior del túnel. La comprobación geométrica automática no encontró terreno atravesando la calzada ni huecos en las estructuras auditadas.

## Límites de esta verificación
- Las capturas y la carrera se generaron en Chromium/Playwright en CI, con renderizado software; no equivalen a una prueba en el teléfono Vivo.
- Las etapas de JDK, Android SDK y APK de prueba aparecieron como **skipped** en el workflow de PR. No se debe interpretar ese resultado como compilación Android exitosa.
- La comprobación física final del cruce y la subida requiere instalar la APK generada para la revisión integrada y probarla en el teléfono.

## Cambios protegidos
- Se conservaron los 575 puntos originales (checksum `fa143730`).
- Se conservó la extensión existente de 171 puntos / 428 m.
- Total: 746 puntos.
- No se modificaron los otros mundos.
