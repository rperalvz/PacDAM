# PacDAM

Juego tipo laberinto («come-cocos») para Android, hecho como proyecto de clase del CFGS **Desarrollo de Aplicaciones Multiplataforma (DAM)** en 2024.

![Captura de la partida](docs/captura-juego.png)
<!-- TODO: añadir captura -->

## Qué hace

- **Login por email**: se escribe un email (sin contraseña). Si no existe en la colección `users` de Firestore, se crea.
- **Partida**: un laberinto de 28x31 casillas con puntos y **un enemigo** que persigue al jugador. El jugador se mueve deslizando el dedo y tiene 3 vidas.
- **Pantalla final**: se muestra al comer todos los puntos o al perder las 3 vidas, con un botón para volver a jugar. La puntuación no aparece en pantalla, pero se guarda en Firestore en `users/{id}/points`: 10 puntos por cada punto comido si se pierde y 1000 fijos si se completa el laberinto.

## Stack

| | Versión |
|---|---|
| Kotlin (`core/`) | 1.9.22 |
| libGDX | 1.12.1 |
| Launcher Android (`android/`) | Java |
| Firebase Firestore | 25.1.1 (plugin `google-services` 4.4.2) |
| Android Gradle Plugin | 8.1.4 |
| Gradle (wrapper) | 8.6 |
| JDK (toolchain) | 17 |
| Android | `minSdk` 23, `targetSdk`/`compileSdk` 35 |

## Arquitectura

- `PacDamMain` (el `ApplicationAdapter` de libGDX) delega el ciclo de vida en `RzKernel`, que recibe la implementación de la base de datos y se la pasa a `RzEngine`.
- `RzEngine` es una máquina de estados (`RzEtapaJuego`: `LOGIN` → `JUEGO` → `FIN`). Cada fotograma dibuja la etapa activa, cuenta las vidas y manda guardar la puntuación al terminar.
- **Stages** (scene2d): `LoginScene` (campo de email y botón) y `FinalStage` (botón «Volver al inicio»).
- **Actors**: `Laberinto` (matriz 28x31 de muros y pasillos, puntos y cálculo de puntuación), `PacMan` (jugador), `Ghost` (enemigo) y `PacDot` (punto). El movimiento es por casillas, con interpolación entre ellas. El enemigo elige en cada casilla la dirección que más le acerca al jugador.
- **Controllers**: `RzGraphicController` dibuja la partida con un `SpriteBatch` y comprueba los eventos (todos los puntos comidos, choque con el enemigo). `RzTactilController` es un `InputProcessor` que convierte un deslizamiento en una dirección. `UserController` guarda en memoria el email de la sesión.
- **Base de datos**: `core` solo conoce la interfaz `DatabaseInterface` (`createUser`, `checkUserExists`, `addScore`, `fetchUserScores`). La implementación está en el launcher Android (`FirestoreController`, en Java), que se inyecta al crear `PacDamMain`. Así `core` no depende de Firebase.
- Los recursos gráficos (`assets/skins/`) se cargan con `SkinLoader` desde `uiskin.atlas`/`uiskin.json`.

## Compilar y ejecutar

Requisitos: JDK 17 o 21 para ejecutar Gradle (`JAVA_HOME`) y el Android SDK, indicado con `ANDROID_HOME` o con `sdk.dir` en `local.properties`. El JDK 17 del toolchain lo descarga Gradle si no está instalado.

```bash
cp android/google-services.json.example android/google-services.json   # ver «Firebase»
./gradlew core:compileKotlin        # compila solo la lógica del juego
./gradlew core:test                 # tests unitarios (JUnit 5)
./gradlew android:assembleDebug     # APK en android/build/outputs/apk/debug/
./gradlew android:installDebug      # lo instala en el dispositivo o emulador conectado
```

### Firebase

El proyecto de Firebase original ya no existe. Para usar uno propio:

1. Crea un proyecto en Firebase, añade una app Android con el paquete `vrrz.pacdam` y activa Firestore.
2. Descarga su `google-services.json` y guárdalo en `android/google-services.json`. Está en `.gitignore`.
3. La app no usa Firebase Auth, así que las reglas de Firestore tienen que permitir leer y escribir en `users` y `users/{id}/points` sin autenticar. Hazlo solo en un proyecto de pruebas.

Con el fichero de ejemplo, la app compila y arranca, pero las llamadas a Firestore fallan.

### Firma de release

```bash
cp keystore.properties.example keystore.properties   # y rellena los valores
./gradlew android:assembleRelease
```

`keystore.properties` y los keystores (`*.jks`, `*.keystore`) están en `.gitignore`. Sin `keystore.properties`, `assembleRelease` genera un APK sin firmar y el build de debug no se ve afectado.

### Recursos gráficos

La hoja de sprites, el laberinto y la fuente se generan con `python3 tools/generar_recursos.py` (necesita Pillow). El origen y la licencia de cada recurso están en [`assets/CREDITS.md`](assets/CREDITS.md).

## Limitaciones conocidas

- Solo hay un enemigo. El atlas tiene sprites para cuatro, pero solo se instancia uno.
- El login no tiene contraseña ni autenticación: cualquiera puede escribir con cualquier email.
- `fetchUserScores` está declarado en `DatabaseInterface`, pero `FirestoreController` no lo implementa, y la pantalla final no muestra la puntuación.
- Tras perder una vida o completar el laberinto, la pausa se hace con `Thread.sleep(2000)` en el hilo de render, así que la app se congela 2 segundos.
- La lógica del juego está acoplada al render: `Laberinto`, `PacMan` y `Ghost` usan `Gdx.graphics` y el `SpriteBatch` directamente, y hay varios singletons globales (`RzKernel`, `RzEngine`, `RzGraphicController`, `Laberinto`). Por eso los tests (`core/test/`) solo cubren el control táctil y la coherencia de los recursos con el código, no la lógica de la partida.
- `build.gradle` declara dependencias que el código no usa (Box2D, Bullet, Ashley, gdx-ai, FreeType, controllers, box2dlights). Hacen el APK más grande (unos 33 MB en debug).
- AGP 8.1.4 está probado hasta `compileSdk` 34 y Gradle avisa al usar 35.

## Qué mejoraría hoy

1. **Separar lógica y render**: sacar el estado de la partida (laberinto, posiciones, colisiones, puntuación) a clases sin libGDX y cubrirlo con tests unitarios.
2. **Más enemigos con IA distinta**: instanciar los cuatro tipos y usar búsqueda de caminos (BFS o A* sobre la matriz) con modos de persecución y dispersión, en lugar de la elección voraz actual.
3. **Login real**: Firebase Auth y reglas de Firestore por usuario. Mostrar la puntuación y un ranking en la pantalla final con `fetchUserScores`.
4. **Bucle sin bloqueos**: sustituir `Thread.sleep` por un estado de pausa con temporizador y quitar los singletons mutables.
5. **Build más ligero y actual**: quitar las dependencias sin uso, unificar la configuración de Android (ahora repartida entre el `build.gradle` raíz y `android/build.gradle`) y actualizar AGP.

## Licencia

El código se distribuye bajo [GPL-3.0-or-later](LICENSE). Los recursos de `assets/` tienen la licencia que indica [`assets/CREDITS.md`](assets/CREDITS.md).
