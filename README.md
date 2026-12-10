# PacDAM

Juego tipo laberinto/come-cocos para Android, hecho como proyecto de clase del ciclo **DAM** (Desarrollo de Aplicaciones Multiplataforma).

- Entrada con email (el usuario se crea en Firestore si no existe).
- Control táctil por deslizamiento; un fantasma persigue al jugador.
- Al acabar la partida, la puntuación se guarda en Firestore (`users/{id}/points`).

## Stack

Kotlin + libGDX 1.12 (`core/`) · launcher Android en Java (`android/`) · Firebase Firestore · Gradle 8.6 · JDK 17 · Android minSdk 23 / target 35.

## Compilar

```bash
./gradlew android:assembleDebug   # genera el APK
./gradlew android:installDebug    # lo instala en el dispositivo conectado
```

Necesita `local.properties` con `sdk.dir`. `gradle.properties` fija `org.gradle.java.home` a una ruta de Windows: ajústala o bórrala.
Hay un APK ya compilado en `android/release/v1.0.apk`.

## Licencia

[GPL-3.0-or-later](LICENSE). Cualquier obra derivada que se distribuya debe publicarse con todo su código fuente bajo la misma licencia.
Los recursos gráficos de terceros que hay en `assets/` mantienen su licencia original.
