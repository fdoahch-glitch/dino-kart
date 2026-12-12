# Dino Kart: reglas para Claude (local y GitHub Actions)

Juego de karts con dinosaurios para niños, en Babylon.js (un solo `index.html`, libs en `babylon_libs`). Objetivo visual: nivel Mario Kart, pero 100% original y prehistórico.

## Estilo visual (obligatorio)
- Cartoon 3D tipo toon: colores saturados y alegres, formas redondeadas, contorno oscuro fino. Nada realista, nada oscuro ni violento.
- Tema prehistórico amigable: botones de piedra y hueso, marcos de fósil, monedas de ámbar, cajas de ítem como huevos, cargador con amonite.
- Fuente de interfaz: Baloo 2 (ya usada en el juego).
- Un kart por dino, mismo modelo base con otro color y la letra del dino. El dino va sentado en el kart.
- Todo original: prohibido copiar modelos, texturas, sonidos, pistas o logos de Mario Kart/Nintendo u otras marcas. Solo CC0 (Kenney, Quaternius, Poly Haven, ambientCG) o hecho aquí.

## Cómo trabajar
- Cambios en rama aparte y Pull Request; nunca empujar directo a `main`.
- Modelos 3D: scripts de Blender en `art/blender/*.py` (ejecutados con `blender -b -P`), exportar GLB a `assets/models/raw/`. El workflow "Assets 3D" los optimiza (gltf-transform) a `assets/models/`.
- Mantener bajo el peso: modelos de pocos polígonos, texturas pequeñas (webp). Debe correr fluido en un celular Vivo.
- Probar con Playwright (carrera completa sin errores en consola) antes de pedir revisión. No inventar resultados: decir qué no se pudo comprobar.
- Nunca guardar claves, keystores ni contraseñas en el repositorio.

## Mecánicas ya existentes (no rehacer)
7 ítems con reparto por posición, escudo, ámbar, derrape con turbo por niveles, protección tras golpe (`k.inv`).
