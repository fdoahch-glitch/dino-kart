# Dino Kart: reglas para Claude (local y GitHub Actions)

Juego de karts con dinosaurios para niños, en Babylon.js (un solo `index.html`, libs en `babylon_libs`). Objetivo visual: nivel Mario Kart, pero 100% original y prehistórico.

## Estilo visual (obligatorio)
- Estilo "Mario Kart": colorido, brillante y suave, colores muy saturados, sombreado suave, formas redondeadas y amigables. SIN contornos negros ni efecto toon (ya probado y descartado). Nada realista, nada oscuro ni violento.
- Tema prehistórico amigable: botones de piedra y hueso, marcos de fósil, monedas de ámbar, cajas de ítem como huevos, cargador con amonite, helechos, volcanes, huesos gigantes.
- Fuente de interfaz: Baloo 2 (ya usada en el juego).
- Un kart por dino, mismo modelo base con otro color y la letra del dino. El dino va sentado en el kart.
- TODO lo visual lo hace Blender (karts, dinos en pose sentada, pistas, props, y botones/iconos de interfaz renderizados a PNG). Babylon solo carga GLB y PNG.
- Todo original: prohibido copiar modelos, texturas, sonidos, pistas o logos de Mario Kart/Nintendo u otras marcas. Solo CC0 (Kenney, Quaternius, Poly Haven, ambientCG) o hecho aquí.

## Cómo trabajar
- Cambios en rama aparte; a `main` solo se sube cuando el usuario lo autoriza de forma explícita (él pide "subir todo").
- Blender corre SOLO en GitHub (workflow "Assets 3D"), nunca localmente. Scripts en `art/blender/*.py` (`blender -b -P`); exportar GLB a `assets/models/raw/` y una imagen de vista previa a `assets/models/preview/` (Cycles en CPU, 32 muestras, 640 px; no usar Eevee). El workflow optimiza los GLB a `assets/models/` y sube las previsualizaciones como artefacto para revisarlas desde el celular.
- Al subir un script a `art/blender/` el workflow corre solo y guarda los resultados en `main`. Las imágenes de interfaz se activan en el juego con la clase CSS `stone` (se aplica sola si el PNG existe).
- Interfaz: renders PNG (botones de piedra, marcos de fósil, iconos) a `assets/ui/`.
- Mantener bajo el peso: modelos de pocos polígonos, texturas pequeñas (webp). Debe correr fluido en un celular Vivo.
- Probar con Playwright (carrera completa sin errores en consola) antes de pedir revisión. No inventar resultados: decir qué no se pudo comprobar.
- Nunca guardar claves, keystores ni contraseñas en el repositorio.

## Mecánicas ya existentes (no rehacer)
7 ítems con reparto por posición, escudo, ámbar, derrape con turbo por niveles, protección tras golpe (`k.inv`).

## Sonido
- Música: archivos mp3 en `assets/audio/` generados con ACE-Step (MIT) por el workflow "Musica IA" (`art/music/`): una canción por mundo (`carrera_<mundo>.mp3`), `menu`, `seleccion`, `final`, `derrota`.
- Efectos y rugidos: síntesis en código (Web Audio, módulo `SND`). Sin sonidos de terceros.
