# Cómo crear mundos y pistas de Dino Kart, paso a paso

Guía para cualquier IA o persona que construya los mundos que faltan. Está escrita a partir del Valle del Toqui, el único mundo terminado (v1.0.47). Léela completa antes de tocar nada y repite estas reglas en cada tarea, para no perder el hilo.

Complementa a `CLAUDE.md` (reglas del proyecto) y a `docs/PROMPT_CHATGPT.md` (lecciones del Toqui). Si algo se contradice, mandan `CLAUDE.md` y lo que diga el dueño en el chat.

## 0. Cómo trabajar (reglas que no se rompen)

1. **Un mundo por rama y un paso por mensaje.** Al terminar un paso, informa y espera el "sigue" del dueño. Mundo nuevo = rama nueva, por ejemplo `atacama-pista`.
2. **A `main` solo se sube cuando el dueño escribe "Fusiona".** Nunca antes. El dueño no quiere hacer pasos manuales: tú haces la rama, el push, la fusión y la publicación cuando lo autorice.
3. **Responde en español, corto y directo.** No repitas lo ya resuelto. Di qué no pudiste comprobar y nunca inventes resultados.
4. **Todo lo visual lo hace Blender**, que corre solo en GitHub Actions (nunca en el computador). El juego (`index.html`) solo carga GLB y PNG. No dibujes escenarios con código en `index.html`.
5. **Todo original.** Prohibido copiar modelos, texturas, pistas, sonidos o logos de Mario Kart, Nintendo u otras marcas. Solo CC0 (Kenney, Quaternius, Poly Haven, ambientCG) o hecho aquí. El estilo se parece a Mario Kart (plástico, colorido, redondeado), sin contornos negros ni efecto toon.
6. **Solo herramientas gratuitas.** El dueño no quiere gastar más.
7. **Nunca guardes claves, keystores ni contraseñas en el repositorio.**
8. **No toques otros mundos** ni la interfaz ni el servidor mientras trabajas en uno.
9. **Nunca bajes la calidad visual.** Si algo queda peor que antes, deshazlo.
10. Cada entrega debe correr fluida en un celular Vivo. No hay forma de probarlo aquí: el dueño lo prueba y manda capturas.

## 1. Estado de los mundos

| Índice | Mundo | Estado | Tema |
|---|---|---|---|
| 0 | Desierto de Atacama | procedural (sin GLB) | dunas, salares, cordillera rojiza |
| 1 | Bosque de Aysén | procedural | bosque austral, helechos, neblina |
| 2 | Volcán Cretácico | procedural | lava, ceniza, fantasía |
| 3 | **Valle del Toqui** | **GLB hecho con Blender** (referencia) | valle verde, puente, túnel, costillas de T-Rex |
| 4 | Humedal de Hornitos | procedural | costa, pozas, juncos |
| 5 | Llanura de Magallanes | procedural | estepa, rocas frías, cumbres nevadas |

"Procedural" quiere decir que hoy el juego dibuja esas pistas con código. Hay que reemplazarlas por una pista de Blender, igual que el Toqui. El orden de los mundos lo fija el arreglo `L` en `index.html` (alrededor de la línea 565). **No cambies ese orden**: la partida guardada del jugador usa el índice.

## 2. Qué es un mundo terminado (los 3 archivos)

Cada mundo con Blender produce tres archivos que el juego lee. Ejemplo con id `toqui`:

- `assets/models/mundo_toqui.glb`: todo el decorado y la pista en un solo GLB. Se genera con `art/blender/mundo_toqui.py` y se optimiza con `gltf-transform`.
- `assets/tracks/toqui.json`: el recorrido que usa el juego. Claves:
  - `id`, `halfWidth` (semiancho de la calzada, 9.6), `spacing` (distancia entre puntos, 2.5 m).
  - `pts`: lista cerrada de `[x, altura, z]` en coordenadas de Babylon. De ahí salen el camino de la IA, las vueltas, la altura del kart y el minimapa.
  - `colliders`: círculos (`t:'c'` con `x, z, r, y, h`) y segmentos (`t:'s'`) para choques con árboles, rocas, cercas y muros.
  - `tunnel`, `ribs`, `bridge`: rangos de índices de `pts`. `cross`: punto del cruce. Si el mundo no tiene esos elementos, déjalos en `null`.
- `assets/models/preview/mundo_<id>*.png`: vistas previas para revisar desde el celular (las sube el workflow como artefacto).

Conversión de ejes: Blender `(x, y, z)` es Babylon `(x, z, y)`. La función `bab()` del script ya lo hace al guardar el JSON.

## 3. Pasos para crear UN mundo nuevo

### Paso 1 · Rama y archivos
1. `git checkout -b <id>-pista` desde `main` actualizado.
2. Copia `art/blender/mundo_toqui.py` a `art/blender/mundo_<id>.py` y cambia `ID = '<id>'` (solo letras minúsculas, números, `_` o `-`, máximo 48; el juego lo valida).
3. No modifiques `mundo_toqui.py` ni `_lib.py`. Las funciones nuevas que sirvan a varios mundos van en un archivo nuevo de `art/blender/`, y el Toqui se migra después, por separado y solo si el dueño lo pide.

### Paso 2 · Línea central (el trazado)
Edita solo la función `centerline()`: devuelve puntos `(x, y, z)` en metros que forman un circuito **cerrado**. El script lo remuestrea a `DS = 2.5` m.

Reglas del trazado:
- **Largo.** El Toqui original mide unos 1.440 m y la vuelta dura solo 35 a 45 s. El dueño lo considera demasiado corto. **Meta: vuelta de 1:30 a 2:00 en el kart base**, o sea unos 3.300 a 4.400 m (1.300 a 1.800 puntos). Es una estimación hecha con la velocidad observada en el Toqui: se calibra con el tiempo real de una vuelta y se corrige.
- **No hagas un ocho** salvo que el diseño lo pida. Cada mundo debe tener un trazado propio: mezcla rectas largas, curvas amplias, horquillas cerradas, subidas y bajadas.
- Ancho constante `HALF = 9.6` salvo que el dueño apruebe otro, porque los karts, la IA y los tests suponen ese ancho.
- Pendiente suave (recomendación, no medida): evita cambios de altura de más de 6 a 8 m cada 100 m, para que el kart no despegue ni se entierre.
- Radio mínimo de curva (recomendación, no medida): unos 28 m. Con menos, el arcén de 14 m de cada lado se solapa consigo mismo.
- Si hay **puente** (un tramo que pasa sobre otro), la diferencia de altura en el cruce debe ser de 8 m o más. Si hay **túnel**, un tramo recto de al menos 90 m.
- Arranque en un tramo recto, lejos de curvas y cruces.
- Después de cambiar el trazado, mira la vista aérea (`mundo_<id>_aerea.png`) antes de seguir.

### Paso 3 · Pista, soleras y arcén (la parte que más falló)
Se generan desde la línea central. No las cambies de estructura sin motivo:
- **Calzada (`pista`):** cinta con `OFF` (desplazamientos laterales) y `DZ` (alturas) para las soleras. Material `tierra` o equivalente.
- **Soleras:** alternan blanco y rojo cada 2 muestras (`solera_a` / `solera_b`).
- **Arcén (`arcen`):** franja continua de tierra a cada lado, de 9.6 a 14 m, que baja suavemente hasta quedar bajo el terreno. **No uses el reparto celda por celda de tierra y pasto sobre la grilla del terreno**: dibuja dientes verdes que cortan la pista.
- **Faldón (`faldon`):** falda bajo el borde de la calzada, que tapa huecos.
- **Terreno (`terreno`):** grilla de 3.5 m. Debe quedar **siempre por debajo** de la calzada (unos 1.4 m al lado de la pista). Antes de cerrar un mundo, comprueba con rayos verticales que en ningún punto el terreno sube más que la pista.
- **Calzada sin luz horneada.** El material de la calzada se dibuja plano (emisivo, una sola vez el color de la textura) y sus colores de vértice quedan neutros. No hornees sombras en la calzada: tiene un test que lo exige.

### Paso 4 · Elementos propios del mundo
Cada mundo tiene al menos 4 elementos que lo distingan (por ejemplo el Toqui tiene puente de piedra, túnel de loma, costillas y cráneo de T-Rex, huevos manchados). Propuesta, para validar con el dueño antes de modelar:

| Mundo | Elementos propuestos |
|---|---|
| Atacama | arcos de roca erosionada, cactus redondeados, salar blanco, geoglifo gigante, campamento minero de juguete |
| Aysén | troncos caídos, helechos grandes, cascada, puente de madera, neblina baja |
| Volcán | ríos de lava (decorativos y seguros), géiseres, puente de roca, cráneo gigante, ceniza |
| Hornitos | pozas con juncos, muelle de madera, flamencos redondeados, dunas costeras |
| Magallanes | picos nevados, glaciar celeste, rocas frías, huesos gigantes, estepa con arbustos |

Cada elemento:
- Va en su propio objeto con **su propio material** (si no, `gltf-transform join` lo mezcla con otro).
- Pasa por el horneado de luz (`bake`) y **no** está en `NOBAKE`.
- Se coloca solo sobre suelo plano (`flat_ok`) y no sobre la calzada ni el arcén.
- Si el kart puede chocar con él, agrega su colisión a `COLLIDERS`.
- Usa esferas de al menos 16 segmentos (`SPH_M`) para que no se vean poligonales. Las lámparas y monedas octagonales se rechazaron antes.

### Paso 5 · Aspecto "plástico"
Lo que el dueño quiere: colorido, brillante, suave y redondeado, con sensación 3D natural.
- Colores muy saturados, claros y cálidos. Los colores oscuros se ven negros porque el juego aplica tono de cine (ACES) y multiplica el color por 1,9. Madera, tierra y piedra deben ser claras.
- El horneado ya aplica brillo suave y borde de luz a los objetos (no al terreno ni a la pista) y +28 % de saturación. Mantén ese tratamiento.
- Texturas casi uniformes con detalle suave: una variación grande se ve exagerada y aparece cuadriculado.
- Formas redondeadas: parapetos de piedras ovaladas, troncos con punta redonda, copas esféricas.
- Para ver el resultado, ábrelo siempre en las capturas del juego, no solo en las vistas previas de Blender.

### Paso 6 · Texturas y materiales
- Se generan por código en `art/blender/_tex.py` (por ejemplo `dirt_road`, `verge_dirt`, `grass2`, `egg`). Copia la función que más se parezca y cámbiale colores y semilla.
- El color base de la calzada es una sola familia de tono. En el Toqui es arena `(.98, .88, .66)`. El test de humo verifica ese número en el Toqui; para un mundo nuevo agrega su propio chequeo con el color elegido, sin debilitar el existente.
- Texturas de 512 px, WebP. Mantén el peso bajo (el GLB del Toqui ya pesa unos 33 MB, que es un máximo razonable para un mundo; no lo superes sin avisar).

### Paso 7 · Troceado
Los objetos grandes (`terreno`, `pista`, `arcen`, `faldon`, `puente`, `tunel`, `costillas`, `hojas`, `cercas`, `muro`, `troncos`, `rocas`, `montanas`) se cortan en celdas de 90 m con la función `chunk()`. Es lo que permite que el celular dibuje solo lo cercano. Si agregas un objeto grande nuevo, súmalo a esa lista.

### Paso 8 · Generar en GitHub
1. Edita `.github/workflows/assets.yml` y agrega, junto a lo del Toqui: la línea `blender -b --python-exit-code 1 -P art/blender/mundo_<id>.py`, la línea `gltf-transform optimize assets/models/raw/mundo_<id>.glb assets/models/mundo_<id>.glb --compress false --texture-compress webp --simplify false --palette false --join false`, y los `git add` de `mundo_<id>.glb`, `raw/mundo_<id>.glb`, `preview/mundo_<id>*.png` y `assets/tracks/<id>.json`. Si tu rama no se llama `toqui-*`, agrégala a la lista `branches` o lánzalo a mano.
2. Sube la rama y ejecuta **una sola vez** `gh workflow run "Assets 3D" --ref <rama>` (el push también dispara el workflow: si lanzas los dos a la vez se pisan). Espera con `gh run watch <id>`, unos 4 a 6 minutos.
3. Trae los resultados con `git pull --rebase origin <rama>`. Cada paso de Blender son otros 4 a 6 minutos, así que agrupa los cambios antes de generar.
4. En este entorno la API GraphQL de GitHub está bloqueada: usa `gh api` (REST). `gh pr list` falla.

### Paso 9 · Conectar el mundo al juego
En `index.html`, en el arreglo `L`, agrega al mundo la propiedad `glb:'<id>'`. Los demás campos (`sky`, `fog`, `road`, `rt`, `gt`, etc.) se conservan: dan el color del cielo, la niebla y el entorno.
- Lo que el juego hace solo cuando hay `glb`: carga `assets/tracks/<id>.json` y `assets/models/mundo_<id>.glb`, convierte los materiales, congela las mallas, sube la luz del hemisferio a 1,12 (en los otros mundos es 0,85), precarga dinos y huevos en la pantalla de carga y espera a que todo esté listo antes de la cuenta regresiva.
- **No cambies esa carga** sin una razón clara. Estas dos líneas evitan los errores más graves:
  - `m.hasVertexAlpha=false` en cada malla del mundo. Sin eso, Babylon trata todo como transparente (sin profundidad) y la pista desaparece bajo el pasto.
  - Desactivar `zOffset` o la prioridad de profundidad de la calzada y las soleras puede reintroducir parpadeos.
- Si el mundo no usa un elemento (por ejemplo túnel), no escribas lógica especial: deja su rango en `null` en el JSON.

### Paso 10 · Pruebas y capturas (obligatorias antes de pedir revisión)
En este orden:
1. `npm run lint`
2. `npm test` (78 pruebas; si una falla por el cambio, entiende por qué antes de editarla. No la debilites para que pase.)
3. `CHROMIUM_PATH=<ruta a chromium> npm run smoke` (debe decir "Prueba de humo OK: carrera sin errores"). Hoy el smoke está escrito para el Toqui: para un mundo nuevo, agrega su verificación equivalente (carrera completa con 0 errores en consola, color de calzada, límites de altura).
4. Capturas con Playwright en 8 puntos del circuito: salida, una curva cerrada, cada elemento especial, el punto más alto, el cruce si lo hay y una vista aérea.
5. Revisa tu `git diff` línea por línea antes de subir.

Si las Pruebas fallan solo en GitHub y pasan en tu equipo, repítelas una vez: la cámara de la prueba depende del tiempo y a veces no alcanza un tramo.

### Paso 11 · Entrega al dueño
Dile en un mensaje corto:
- Qué archivos cambiaron y por qué.
- Resultado de lint, test y smoke.
- Qué no pudiste comprobar (siempre: rendimiento y color en su Vivo).
- Termina con la pregunta en un párrafo aparte: "¿Fusiono la rama `<rama>` a `main` y publico la v1.0.X?"

### Paso 12 · Fusionar y publicar (solo con "Fusiona")
1. Sube la versión en `package.json`, línea 3 (`"version"`). `package-lock.json` se deja como está.
2. Fusiona la rama a `main` con `git merge --no-ff` y haz `git push origin main`.
3. El workflow `auto-release.yml` dispara `release.yml`, que genera el APK, el instalador de Windows y los archivos `SHA256SUMS.txt` y `SHA256SUMS.txt.sig`. Espera a que terminen y confirma que la versión aparece en la última release.
4. Avísale al dueño qué debe mirar en su Vivo y que use el botón "Marcar error" si algo falla.

## 4. Errores que ya costaron caros (no los repitas)

1. **Todo el mundo se dibujaba transparente.** Las mallas GLB traen color de vértice con alfa y Babylon las manda a la cola de transparentes: no escriben profundidad y se ordenan por distancia. Resultado: el pasto tapaba la pista, aparecían y desaparecían elementos, y cambiaban los colores. Arreglo: `hasVertexAlpha=false`. Hay un test que lo exige. Las pruebas en Chrome de escritorio no lo muestran, por eso solo se vio en el celular.
2. **La calzada con doble textura.** Usar la misma textura como difusa y como emisiva la multiplicaba por sí misma y daba naranja plano. Hoy la emisiva es solo color blanco.
3. **Dientes verdes.** Repartir tierra y pasto celda por celda en una grilla de 3.5 m deja un borde de sierra. Se arregló con la franja `arcen`.
4. **Terreno cerca o sobre la pista.** Medir siempre con rayos verticales en todo el circuito. Una medición con mal signo de `z` dio resultados falsos durante horas.
5. **Capturas inconclusas.** Si el kart aparece sobre el pasto en una captura, no es el "desvío" de la cámara: la pista no se está dibujando. Compáralo con la pista real.
6. **Materiales que se recompilan en pleno juego** hacen que la pista desaparezca varios segundos. Nada debe cambiar un material después de la precarga.
7. **Elementos que cargan tarde** (dinos y huevos de ítem) se cargan ahora en la pantalla de carga. Cualquier modelo nuevo que cargue el juego debe hacerlo igual.
8. **Colores oscuros o lisos** se ven negros o planos con ACES. Siempre más claros y con detalle suave.
9. **Dos ejecuciones de Blender a la vez** sobre la misma rama pisan sus resultados. Una a la vez.
10. **Portales de túnel con la cara hacia adentro** muestran un disco gris desde el interior: revisa el sentido de los polígonos de las tapas.
11. **Paredes de túnel que terminan en el suelo** dejan ver un borde hueco cuando el kart se va a la orilla. Las paredes deben bajar bajo el suelo.
12. **Texto y botones de la interfaz superpuestos.** Revisa en una pantalla de 2400×1080 que "Marcar error", la barra TURBO, la posición y el cronómetro no se tapen.

## 5. Ideas por fases (aún no existen en el juego)

El dueño pidió además **saltos** y **atajos**, que hoy no están en la mecánica:
- **Saltos (rampas):** requieren que el juego maneje velocidad vertical, vuelo y aterrizaje, y una cámara que acompañe. Es trabajo en `index.html`, no solo en Blender.
- **Atajos:** un desvío más corto, por ejemplo por el túnel, que cuente como vuelta, que la IA pueda tomar y que no permita trampas. Requiere cambios en los checkpoints.

Orden recomendado: 1) un mundo con trazado largo y variado, 2) saltos, 3) atajos, 4) los otros mundos. No empieces 2 y 3 sin que el dueño lo pida, porque cambian la lógica del juego.

## 6. Lista final por mundo (marca antes de pedir "Fusiona")

- [ ] Rama propia, sin tocar otros mundos.
- [ ] Vuelta de 1:30 a 2:00, trazado propio, arranque recto.
- [ ] Terreno siempre bajo la pista; pista visible en todo el circuito.
- [ ] `hasVertexAlpha=false` sigue en la carga y su test pasa.
- [ ] Al menos 4 elementos propios con su material y colisión.
- [ ] Colores vivos y claros; sin objetos octagonales ni planos.
- [ ] Lint, test y smoke pasan; capturas de 8 puntos revisadas.
- [ ] Las Pruebas de GitHub pasan en la rama.
- [ ] Informe al dueño con lo que no se pudo comprobar.
- [ ] Solo con "Fusiona": versión sube, fusión, publicación verificada.
