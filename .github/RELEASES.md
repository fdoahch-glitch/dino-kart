# Publicar actualizaciones

El botón **Buscar actualización** compara la versión instalada con el último release estable de GitHub. Si hay una versión más reciente, abre la página del release; desde allí se descarga el instalador de Windows o el APK. Android puede pedir permiso para instalar aplicaciones descargadas fuera de Play Store.

## Firma del APK (por ahora, sin secretos)

El APK se compila con la clave de depuración que Android crea automáticamente, así que no hace falta configurar nada. Sirve para instalar y probar en el celular. Para publicar en Play Store, o para que las actualizaciones se instalen sin desinstalar, habrá que firmar con una clave propia (más adelante se puede volver a agregar la firma con secretos).

## Crear un release

Desde la raíz del proyecto, aumenta la versión con npm (por ejemplo, `npm version patch`) y sube el commit junto con su etiqueta:

```powershell
git push origin main --follow-tags
```

La etiqueta `vMAJOR.MINOR.PATCH` debe coincidir con `package.json`. GitHub Actions compila el instalador NSIS de Windows y el APK, y publica ambos en el release. También se puede ejecutar manualmente el workflow seleccionando una etiqueta válida.

Al pasar más adelante a una clave propia, la primera instalación exigirá desinstalar el APK anterior, porque Android no permite cambiar de clave en una actualización.
