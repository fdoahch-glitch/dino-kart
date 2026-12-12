# Publicar actualizaciones

El botón **Buscar actualización** compara la versión instalada con el último release estable de GitHub. Si hay una versión más reciente, abre la página del release; desde allí se descarga el instalador de Windows o el APK. Android puede pedir permiso para instalar aplicaciones descargadas fuera de Play Store.

## Preparar la firma Android una sola vez

Cada APK que actualice una instalación existente debe estar firmado con la misma clave. Crea una clave de publicación en Android Studio (**Build > Generate Signed Bundle / APK > APK > Create new**) y guarda una copia de seguridad segura. No subas el archivo de clave al repositorio ni lo envíes por chat.

En **Settings > Secrets and variables > Actions** del repositorio, añade estos secretos:

- `ANDROID_KEYSTORE_BASE64`: contenido del archivo keystore codificado en Base64.
- `ANDROID_KEYSTORE_PASSWORD`: contraseña del keystore.
- `ANDROID_KEY_ALIAS`: alias de la clave.
- `ANDROID_KEY_PASSWORD`: contraseña de la clave.

En Windows, con GitHub CLI autenticado, puedes cargar el keystore sin imprimir el Base64 en la terminal:

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("C:\ruta\segura\dinokart-release.jks")) |
  gh secret set ANDROID_KEYSTORE_BASE64 --repo fdoahch-glitch/dino-kart
```

Configura las tres contraseñas/alias restantes como secretos desde la página de configuración del repositorio. La clave y sus contraseñas no deben guardarse en el repositorio.

## Crear un release

Desde la raíz del proyecto, aumenta la versión con npm (por ejemplo, `npm version patch`) y sube el commit junto con su etiqueta:

```powershell
git push origin main --follow-tags
```

La etiqueta `vMAJOR.MINOR.PATCH` debe coincidir con `package.json`. GitHub Actions compila el instalador NSIS de Windows y el APK firmado, y publica ambos en el release. También se puede ejecutar manualmente el workflow seleccionando una etiqueta válida.

El APK de publicación no podrá compilarse hasta configurar los cuatro secretos de firma. Mantén una copia segura de la clave: perderla impide publicar APK que actualicen las instalaciones existentes.

La primera instalación del APK de release puede requerir desinstalar una versión anterior firmada con otra clave (por ejemplo, un APK debug local). Después de instalar el primer APK firmado de release, las versiones futuras podrán instalarse como actualizaciones normales.
