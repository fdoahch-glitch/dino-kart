# Dino Kart · Chile

Juego de carreras 3D con dinosaurios chilenos, basado en Babylon.js. El mismo motor se empaqueta para Android y PC Windows; las librerías del juego se sirven localmente, sin CDN durante la partida.

## Estado del proyecto y tareas pendientes

> **Si eres ChatGPT u otra IA: lee primero `docs/PROMPT_CHATGPT_PASOS.md` (instrucciones paso a paso), luego `CLAUDE.md`, `docs/PROMPT_CHATGPT.md` y la imagen `docs/referencia/objetivo-toqui.jpg`. Haz un solo paso por mensaje y espera "sigue".**

> Lista viva: quien termine una tarea la marca con `[x]` y anota la versión. Última actualización: 22-dic-2026 (corrección del paso elevado Toqui, PR #33).
> **Imagen objetivo (manda sobre todo lo demás):** [docs/referencia/objetivo-toqui.jpg](docs/referencia/objetivo-toqui.jpg). Guía completa para asistentes: [docs/PROMPT_CHATGPT.md](docs/PROMPT_CHATGPT.md) y [CLAUDE.md](CLAUDE.md).

### Expansión de pista del Valle del Toqui (prioridad actual)

**Regla inalterable:** conservar el circuito original y todos sus elementos; la ampliación se construye como geometría nueva, conectada al recorrido existente. No se rediseña ni se reemplaza la pista original.

| Tarea | Alcance | Estado |
|---|---|---|
| Conservar circuito original | Mantener los 575 puntos originales, sus mallas y sus elementos en las mismas posiciones. | Verificado: checksum `fa143730`; los 575 puntos originales se conservan. |
| Añadir tramo nuevo | Extensión independiente conectada al circuito actual. | Generado: +428 m y 171 puntos; recorrido total de 746 puntos. |
| Subidas y bajadas | Desnivel real en la nueva calzada, sin alterar las alturas del trazado original. | Generado: 19,50 m de rango; tramo elevado 6 m sobre el terreno; pendiente máxima 0,53. |
| Curvas nuevas | Curvas amplias en el tramo agregado, sin modificar las curvas existentes. | Generado: curva de radio 68 m y giro acumulado de 356,7°. |
| Saltos | Rampas visibles y activación de la física de salto solo en el tramo nuevo. | Dos rampas y activadores en los puntos 473 y 508. |
| Seguridad y continuidad | Cercas, soportes, colisiones y unión continua con la pista actual. | Regeneración GLB/JSON completada; la prueba de humo de carrera y colisiones pasó en el commit `a971159`. |
| Paso elevado y subida sin intersección visual | Intradós continuo en la pista original y en la ampliación; faldón ajustado para no atravesar el terreno. | Implementado y auditado: despeje vertical de 9,06 m; terreno sobre pista 0, intrusiones en bordes 0. PR #33. |
| Verificación | Carrera automatizada, auditoría geométrica, capturas y prueba en dispositivo Android. | Carrera y auditoría de los seis mundos verdes; capturas de puente, túnel y recorrido revisadas. APK/dispositivo físico aún pendientes de validación. |


### Verificación del paso elevado (22-dic-2026)
- [x] Carrera completa de Valle del Toqui en Playwright: finalizó sin errores de consola ni de carga.
- [x] Auditoría Toqui: 746 puntos; 0 puntos inválidos o duplicados; 0 límites incorrectos; 0 huecos en centro/bordes; 0 terreno sobre la calzada; 0 intrusiones de terreno, cercas, solapamientos, puente o túnel.
- [x] Auditoría de los seis mundos: todos cargaron; 0 puntos inválidos/duplicados; 0 cortes, terreno sobre calzada, intrusiones o huecos de cercas; sin curvas bruscas ni segmentos excesivos.
- [x] Capturas automáticas revisadas: 24 sectores del recorrido, aproximación/tramo/salida del puente e interior/aproximación/salida del túnel. Artefacto de Actions: `capturas-playwright-toqui` (run 50936124036).
- [ ] Prueba física en el teléfono Vivo: no puede certificarse desde el navegador de escritorio; requiere instalar la APK de la nueva revisión y comprobar el cruce y la subida en el dispositivo.
- [ ] La compilación de APK de prueba se omitió en el workflow de PR; la APK instalable se generará en el flujo de publicación tras integrar la corrección.

### Hecho
- [x] Valle del Toqui modelado por Blender (pista en 8, puente, túnel, costillas, calavera, volcán, lagunas) y cargado como GLB (v1.0.19–v1.0.25)
- [x] Física alineada con el modelo (el GLB se cargaba espejado en X) (v1.0.20)
- [x] Cuenta regresiva 3‑2‑1 después de la pantalla de carga (v1.0.21)
- [x] Cielo azul con nubes y sol; niebla lejana (v1.0.22, v1.0.25)
- [x] Luz y sombras cocinadas en colores de vértice (Blender) (v1.0.23)
- [x] Pasto con textura (parches, matitas, flores) y cerros redondeados (v1.0.24)
- [x] Rocas solo sobre suelo plano, claras (v1.0.25)

### Pendiente: Valle del Toqui (único mundo en trabajo; NO tocar los otros hasta que el usuario lo autorice)
- [x] **Cerca de troncos** visible en el juego; postes redondeados con alturas variadas y travesaños tipo tronco (paso 4, rama `toqui-paso-4-cercas`; pendiente de revisión y fusión).
- [ ] Muro de piedra redondeada al pie de las lomas (como en la imagen objetivo)
- [ ] Túnel dentro de un cerro con pasto encima (como en la imagen objetivo)
- [ ] Pista de tierra más clara y arenosa (mejoró en v1.0.27; aún se ve café en tramos sombreados)
- [ ] Árboles: coníferas escalonadas y copas redondas más cuidadas
- [ ] Huevos gigantes manchados sobre el pasto (más grandes y bonitos)
- [ ] Flores, matas y letreros de curva (chevron) cerca de la pista
- [ ] Calavera gigante: ojos a los lados y dientes visibles
- [ ] Revisar interior del túnel (iluminación) y puente
- [ ] Mostrar la comparación captura vs. imagen objetivo antes de cada release

### Pendiente: personajes e interfaz (también deben hacerse en Blender)
- [ ] Un kart por dino estilo imagen objetivo (ruedas anchas, escapes, dino sentado), modelado en Blender
- [ ] Cajas de ítem de cristal arcoíris, monedas doradas, flechas de turbo y partículas (modelos/PNG de Blender)
- [ ] HUD con marcos de hojas y piedra como la imagen objetivo (PNG de Blender)

### Pendiente: rendimiento y calidad
- [ ] Medir FPS y memoria en el celular Vivo (hoy solo hay pruebas en navegador de servidor)
- [ ] Reducir tiempo de carga del GLB sin bajar la calidad visual
- [ ] Repetir el proceso con los otros 5 mundos (solo cuando el usuario lo pida)

### Pendiente: seguridad y mantenimiento
- [ ] El usuario debe borrar su copia local de la clave privada de firma del actualizador (`UPDATE_SIGN_KEY` ya vive solo en Secrets)
- [ ] El instalador de Windows no está firmado
- [ ] Borrar ramas viejas (`mundos2`…`mundos7`) cuando ya estén fusionadas

## Plataformas

- **Android:** aplicación Capacitor; puede instalarse como APK.
- **PC Windows:** aplicación Electron; genera instalador `.exe`.
- **Web local:** servidor Express opcional para ejecutar el juego en navegador.
- El juego está diseñado para jugarse en horizontal; Android bloquea la orientación en paisaje y la interfaz avisa si un dispositivo móvil está en vertical.

El motor principal está en [index.html](index.html).

## Mundos y dinosaurios

Las pistas recorren el Desierto de Atacama, el Bosque de Aysén, el Valle del Toqui, el Humedal de Hornitos y la Llanura de Magallanes. También se conserva un circuito volcánico de fantasía, que no representa una localidad fósil concreta. Los escenarios mezclan paisajes chilenos con elementos prehistóricos por motivos de juego; no son reconstrucciones científicas exactas de cada ambiente.

El elenco incluye Chilesaurus, Atacamatitan, Arackar licanantay, Gonkoken nanoi y Stegouros elengassen. Las fichas evitan presentar como certezas la clasificación debatida de Chilesaurus o llamar hadrosaurio a Gonkoken; el arma de cola de Stegouros se representa como osteodermos aplanados.

Referencias paleontológicas: [Chilesaurus](https://doi.org/10.1038/nature14307), [Atacamatitan](https://doi.org/10.1590/s0001-37652011000100011), [Arackar](https://doi.org/10.1016/j.cretres.2021.104802), [Gonkoken](https://doi.org/10.1126/sciadv.adg2456) y [Stegouros](https://doi.org/10.1038/s41586-021-04147-1).

## Ejecutar en navegador

```powershell
cd server
npm start
```

Abre `http://localhost:8080`. Babylon.js y los recursos del juego se cargan desde archivos locales. El servidor solo publica `index.html`, `babylon_libs` y `assets`.

### Jugar con amigos

- **Mismo computador:** menú «Con amigos» → «Jugar 2 aquí» (pantalla dividida).
- **Misma red Wi-Fi:** en la app de PC, «Con amigos» → «Abrir sala en este computador» muestra la dirección; los demás la abren en el navegador (o la escriben en la app) y entran con el código de 4 letras. También sirve `cd server && npm start`.
- **Por internet:** el mismo servidor alojado en un hosting con Node.
- **Reto por chat:** al terminar una carrera, «Retar a un amigo» envía tu fantasma en un enlace o código.

El servidor también cuenta de forma anónima carreras y usos de compartir (`GET /m`). La versión web se publica a mano con el workflow «Publicar web».

## Compilar Android

Instala Node.js, Android Studio con Android SDK y un JDK compatible con la versión de Gradle del proyecto. Después, desde la raíz:

```powershell
npm install
npm run android:apk
```

El APK de depuración se genera en `android/app/build/outputs/apk/debug/app-debug.apk`. Antes de compilar manualmente desde Android Studio, ejecuta `npm run android:sync`; para abrir el proyecto, ejecuta `npm run android:open`.

Si necesitas regenerar la plataforma Android, ejecuta `npm run android:add` una sola vez antes de sincronizar.

## Compilar PC Windows

```powershell
npm install
npm run desktop:windows
```

El instalador x64 se genera en `release/`. Para probar la aplicación empaquetada sin crear un instalador, usa `npm run desktop:dir`.

## Controles

- **PC:** flechas o WASD para girar; Shift o Espacio para derrapar; E o flecha arriba para usar un ítem; R para reaparecer; Escape para pausar.
- **Android:** controles táctiles en pantalla; la inclinación del dispositivo se puede activar en ajustes si el dispositivo la soporta.
- También admite mandos y multijugador local en pantalla compartida.

`npm install` y las compilaciones necesitan conexión para descargar herramientas. Una vez instalada la aplicación, la carrera y el motor 3D usan recursos locales.