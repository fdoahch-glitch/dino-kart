# Dino Cart - Carrera Jurásica de Chile

## Motor principal fusionado

La raíz del servidor ejecuta el motor Dino Kart avanzado y sus mejoras procedurales en [index.html](index.html). La aplicación usa los archivos locales de `babylon_libs/` y se inicia con `npm start` desde `server/`.

El prototipo anterior permanece disponible como [index-old.html](index-old.html). La ruta [index3d.html](index3d.html) mantiene el motor fusionado como acceso alternativo.

## Descripción
Juego de carreras de dinosaurios desarrollado con HTML5 Canvas 2D. Incluye todas las mecánicas de juego, pistas procedimentales, power-ups, oponentes AI y HUD completo.

## Características Principales

### Gameplay Completo
- **6 oponentes AI** con inteligencia artificial de navegación de checkpoints
- **3 vueltas** campeonato con sistema de posiciones
- **4 power-ups**: boost, nitro, shield, score
- **Drift mechanics**: Shift para curvas cerradas con penalización de speed
- **Boost system**: Espacio para aceleración, se recarga en checkpoints

### Pistas
- Pista procedural generada con 100 puntos
- 25 checkpoints por vuelta
- Líneas de carretera dibujadas con guiones discontinuos
- Límites de pista para mantener al jugador en curso

### HUD y Estadísticas
- Contador de vueltas (1/3)
- Posición en tiempo real
- Medidor de boost con colores por rango
- Mejores tiempos de vuelta
- Sistema de puntuación

### Pantallas
- Menú principal con inicio de campeonato
- Pantalla de juego activa
- Menú de pausa
- Pantalla de victoria al completar 3 vueltas

## Controles

| Tecla | Acción |
|-------|--------|
| ← → | Mover kart |
| Space | Boost (gasta barra, recarga en checkpoints) |
| Shift | Drift para curvas cerradas |

## Requisitos del Sistema

- Cualquier navegador moderno (Chrome, Firefox, Safari, Edge)
- Sin dependencias externas - archivo HTML standalone
- Resolución mínima: 480p recomendada
- Funciona en escritorio y dispositivos móviles

## Archivos Importantes

- `index.html`: Archivo principal con la identidad Dino Cart y el juego completo
- `style.css`: (No separado - estilos inline en index.html)
- `README.md`: Esta documentación

## Cómo Jugar

1. Abrir `index.html` en cualquier navegador
2. Hacer clic en "Iniciar Expedición"
3. Usar las flechas para mover, Space para boost, Shift para drift
4. Completar 3 vueltas ganando posiciones contra oponentes AI
5. Presionar "Jugar de Nuevo" o "Menú Principal" después de victoria

## Desarrollo

El juego fue creado completamente con JavaScript puro y HTML5 Canvas, sin requerir:
- Motores 3D (Babylon.js, Three.js, etc.)
- Libraries externas
- Assets de texturas externas
- Servidores de juegos

Todo el contenido se genera proceduralmente mediante código JavaScript.