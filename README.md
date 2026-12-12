# Dino Kart · Chile

Juego de carreras 3D con dinosaurios chilenos, basado en Babylon.js. El mismo motor se empaqueta para Android y PC Windows; las librerías del juego se sirven localmente, sin CDN durante la partida.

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

El servidor incluye salas Socket.IO para multijugador, pero el juego todavía no las usa: hoy se juega en solitario contra dinosaurios controlados por la IA.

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