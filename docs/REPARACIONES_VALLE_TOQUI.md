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
| 1 | Física y colisiones: evitar giro infinito, bloqueo y contactos persistentes entre karts; recuperación segura | EN CURSO |
| 2 | Materiales de pista: calzada de color estable; conservar soleras rojas/blancas; eliminar parpadeos y z-fighting | PENDIENTE |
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
