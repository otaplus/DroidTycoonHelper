# Contexto del Proyecto — Droid Tycoon Helper (Windows + Android)

Este documento resume la arquitectura, reglas de diseño, fuentes de datos, entorno de compilación y pendientes técnicos para que cualquier agente de IA o desarrollador pueda continuar el trabajo sin redescubrir el repositorio.

---

## 1. Objetivo y reglas estrictas de idioma

Aplicación compañera para **Star Wars: Droid Tycoon** (Fortnite Creative), inspirada en `https://droidarchives.co.uk/`, disponible en dos formatos sincronizados desde los mismos archivos JSON:
1. **Aplicación de escritorio portable para Windows** (`dist/DroidTycoonHelper.exe`).
2. **Aplicación móvil Android** enfocada en el catálogo y guía rápida de Rebirths (`dist/DroidTycoonCatalogo.apk`).

### Reglas de idioma obligatorias
- **Toda la interfaz, etiquetas, menús, estados, descripciones, calculadoras y guías van en español.**
- **Todos los nombres propios de los droids deben mantenerse siempre en inglés** exactamente como aparecen en el juego / Droid Archives (`MOUSE`, `PIT`, `GONK`, `BDX EXPLORER`, `R2-D2`, `C-3PO`, `CHOPPER`, `X-ONK`, `B2EMO`, `B1 MERCENARY`, etc.).
- No traducir nombres de droids al español bajo ninguna circunstancia.

---

## 2. Estructura actual del proyecto

```text
D:\Programacion\Droid tycoon acompañante\
├── main.py                          # Entrada Windows (DPI awareness + DroidTycoonApp)
├── requirements.txt                 # customtkinter==6.0.0, pyinstaller==6.22.3, pillow==13.0.0
├── build_exe.ps1                    # Compila dist/DroidTycoonHelper.exe (--onefile --windowed)
├── build_apk.ps1                    # Compila dist/DroidTycoonCatalogo.apk con Gradle 9.6.0
├── DroidTycoonHelper.spec           # Generado por PyInstaller
├── contexto.md                      # Este archivo
├── data/                            # ÚNICA FUENTE DE VERDAD (compartida entre PC y Android)
│   ├── droids.json                  # schema_version: 2 (114 droids, 28 fusiones, 6 variantes)
│   ├── progression.json             # schema_version: 1 (Rebirths 1-9, checklist 4 fases, tips)
│   └── images/                      # 114 retratos PNG 256x256 (id.png); los usan escritorio y Android
├── tools/
│   └── fetch_droid_images.ps1       # Descarga y optimiza los retratos desde Droid Archives
├── src/
│   ├── __init__.py
│   ├── paths.py                     # Rutas dev/frozen, %AppData%\DroidTycoonHelper y migración de esquema
│   ├── models.py                    # Dataclasses + format_credits() + format_duration()
│   ├── data_loader.py               # Lectura y validación de JSON con DataLoadError en español
│   ├── state_manager.py             # Persistencia atómica en %AppData%\DroidTycoonHelper\user_state.json
│   ├── economy.py                   # Cálculo de economía, Icónicos %/s, ROI, Rebirths y Crítico/Multi-Strike
│   ├── images.py                    # Resolución de data/images (bundle, junto al .exe o %AppData%)
│   └── ui/
│       ├── __init__.py
│       ├── theme.py                 # Paleta oscura gaming (COLORS, RARITY_COLORS, CATEGORY_COLORS)
│       ├── app.py                   # Ventana principal CTk (Siempre visible, Opacidad, Modo compacto, Recargar JSON)
│       ├── droid_images.py          # CTkImage por droid con caché (Pillow)
│       ├── catalog_tab.py           # Catálogo con retratos + buscador + filtros + ficha + tabla de variantes
│       ├── calculator_tab.py        # KPIs, multiplicador, planificador Rebirth, ROI, Crítico y Multi-Strike
│       └── guide_tab.py             # Checklist interactivo por fases, progreso global y tabla de Rebirths
├── tests/
│   └── test_core.py                 # 7 pruebas unitarias (unittest)
├── android/                         # Proyecto Android nativo ligero (Java + WebView offline + SharedPreferences)
│   ├── build.gradle.kts             # AGP 9.5.3
│   ├── settings.gradle.kts
│   ├── gradle.properties            # Incluye android.overridePathCheck=true por la 'ñ' en la ruta
│   ├── local.properties             # sdk.dir=C:\Users\Win10Pc\AppData\Local\Android\Sdk
│   └── app/
│       ├── build.gradle.kts         # compileSdk=37, minSdk=24, targetSdk=36; syncSharedGameData copia ../data/*.json y ../data/images
│       └── src/main/
│           ├── AndroidManifest.xml  # com.droidtycoon.catalogo / MainActivity
│           ├── java/com/droidtycoon/catalogo/MainActivity.java  # WebView + AndroidBridge (@JavascriptInterface)
│           ├── assets/
│           │   ├── index.html       # UI móvil oscura en español (Catálogo con retratos + Guía de Rebirths)
│           │   ├── droids.json      # Copiado automáticamente por Gradle (task syncSharedGameData)
│           │   ├── progression.json # Copiado automáticamente por Gradle (task syncSharedGameData)
│           │   └── images/          # 114 retratos copiados desde ../data/images por Gradle
│           └── res/                 # strings.xml, styles.xml, mipmap-anydpi-v26, mipmap-xhdpi/ic_launcher.png
└── dist/
    ├── DroidTycoonHelper.exe        # Binario portable Windows (~26 MB, incluye retratos y Pillow)
    └── DroidTycoonCatalogo.apk      # APK debug firmado v2 (~8.2 MB, incluye retratos)
```

---

## 3. Esquema y origen de los datos (`data/`)

### `data/droids.json` (`schema_version: 2`)
- **Total actual:** **114 droids** (verificados contra `https://droidarchives.co.uk/#/droids`) y **28 fusiones** (verificadas contra `#/fusion-lab`).
- **Variantes (`material_tiers`):** `base` (`Base`, x1/x1), `gold` (`Oro`, x6/x4), `diamond` (`Diamante`, x35/x16), `rainbow` (`Arcoíris`, x220/x64), `beskar` (`Beskar`, x1400/x256), `galactic` (`Galáctico`, x9000/x1024).
- **Campos de cada droid:**
  - `id` (slug único), `name` (en inglés exacto), `category` (`Trabajador`, `Astromecánico`, `Combate`, `Protocolo`), `rarity` (`Común`, `Raro`, `Épico`, `Legendario`, `Mítico`, `Icónico`).
  - `is_fusion` (bool) y `fusion_recipe` (lista de 3 nombres exactos en inglés; vacío si no es fusión).
  - `base_income_per_sec` (ingreso plano en créditos/s) vs `income_percent` (`15` o `25` para los 13 droids `Icónico` que otorgan `%/s` en lugar de créditos planos).
  - `base_cost`: **Nota importante**: el listado `#/droids` de Droid Archives no muestra precios de compra en créditos; los valores actuales de `base_cost` son **estimaciones editables** proporcionales a rareza e ingreso base (`0` para Icónicos). Si en el futuro se extraen costos exactos de las fichas individuales `#/droid/<slug>`, actualizar solo `base_cost` en `droids.json`.
  - `required_in_rebirths`: lista de niveles de Rebirth (1–9) donde se exige ese droid.

### `data/progression.json` (`schema_version: 1`)
- `rebirths`: niveles 1 al 9 con `credit_cost`, `reward`, `requirements` (`droid` + `tier_id`) y `tip`.
- `checklist_phases`: 4 fases de progresión en español.
- `quick_tips`: reglas clave (ej. una variante superior cubre requisitos inferiores; en fusión manda la variante del ingrediente más bajo; los droids deben estar desplegados en base/lounge).

### Persistencia y migración automática
- **Windows:**
  - Progreso y preferencias de ventana: `%AppData%\DroidTycoonHelper\user_state.json` (`src/state_manager.py`).
  - Datos editables junto al `.exe`: `data/droids.json` y `data/progression.json`.
  - En `src/paths.py`, `ensure_editable_data_files()` compara `schema_version` entre los JSON empaquetados y los de la carpeta `data/` del usuario; si el empaquetado tiene una versión mayor, crea un respaldo `.vX.bak.json` y actualiza el archivo. **Importante:** si en el futuro modificas `droids.json` o `progression.json`, incrementa `"schema_version"` para que los usuarios que ya ejecutaron el `.exe` reciban la actualización automáticamente.
- **Android:**
  - Estado guardado en `SharedPreferences` (`droid_tycoon_catalogo_prefs`, clave `user_state_json`) vía `AndroidBridge`.

### Imágenes de los droids (`data/images/`)
- **Un PNG por droid**, nombrado con el `id` de `droids.json` (ej. `mouse.png`), 256×256 px y fondo transparente.
- **Origen:** retratos `DEFAULT` publicados en `https://droidarchives.co.uk/data/droids.json` (campo `portraits.DEFAULT`), emparejados por el nombre exacto en inglés.
- **Consumo en Android:** la tarea Gradle `syncSharedGameData` copia `data/images` a `android/app/src/main/assets/images` y `index.html` las referencia como `images/<id>.png` (miniatura de 58 px en la tarjeta del catálogo y 168 px en la ficha).
- **Escritorio:** `src/images.py` resuelve la carpeta (bundle de PyInstaller o proyecto) y `src/ui/droid_images.py` crea y cachea los `CTkImage` por (droid, tamaño). Se muestran a 44 px en la lista y 132 px en la ficha. `DroidTycoonHelper.spec` empaqueta `data/images` y requiere Pillow.
- **Actualizar:** ejecutar `tools/fetch_droid_images.ps1` (ver comandos). Si añades droids a `droids.json`, vuelve a ejecutarlo; los que no tengan retrato muestran la tarjeta sin imagen (`onerror` oculta el elemento) sin romper la interfaz.

---

## 4. Entorno de desarrollo, pruebas y compilación

### Entorno verificado en esta máquina Windows
- **Python global:** `3.14.7` (`customtkinter 6.0.0` instalado también globalmente para permitir ejecutar `main.py` desde IDLE).
- **Entorno virtual del proyecto:** `.venv\` (contiene `customtkinter==6.0.0` y `pyinstaller==6.22.3`).
- **Java JDK para Android:** Android Studio JBR (OpenJDK `25.0.4.1`) en `F:\Program Files\Android\Android Studio\jbr`.
- **Android SDK:** `C:\Users\Win10Pc\AppData\Local\Android\Sdk` (`platforms\android-37.0`, `build-tools\36.0.0`).
- **Gradle en caché:** `gradle-9.6.0` bajo `%USERPROFILE%\.gradle\wrapper\dists\gradle-9.6.0-bin\`.

### Comandos exactos

**1. Ejecutar pruebas unitarias (7 tests):**
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

**2. Ejecutar la app de escritorio en desarrollo:**
```powershell
.\.venv\Scripts\python.exe main.py
```

**3. Compilar el ejecutable portable de Windows (`dist\DroidTycoonHelper.exe`):**
```powershell
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
```

**4. Compilar el APK de Android (`dist\DroidTycoonCatalogo.apk`):**
```powershell
powershell -ExecutionPolicy Bypass -File .\build_apk.ps1
```
*(Nota: `android/gradle.properties` mantiene `android.overridePathCheck=true` porque la ruta raíz contiene la letra `ñ` en `acompañante`. No eliminar esa línea si el proyecto sigue en esta ruta).*

**5. Regenerar las imágenes de los droids (`data\images\`):**
```powershell
powershell -ExecutionPolicy Bypass -File .\tools\fetch_droid_images.ps1
```
*(Requiere conexión a internet. Acepta `-Size 512` para más resolución y `-Force` para sobrescribir.)*

---

## 5. Ideas / próximos pasos sugeridos para futuras iteraciones

Cuando el usuario quiera ampliar la aplicación, estas son las mejoras de mayor valor:
1. **Completar datos exactos desde `#/droid/<slug>` en `droidarchives.co.uk`:** extraer costos reales por variante (cuando existan), tiempos de fabricación/misión exactos y notas/traits de cada uno de los 114 droids.
2. **Ampliar Rebirths (10–50) y Super Rebirth (SRB) / Cristales Nova:** añadir ciclos y rutas adicionales en `data/progression.json` y un planificador de árbol de mejoras de Cristales Nova.
3. **Planificador de Base (Base Planner):** replicar en una pestaña dedicada la distribución de ranuras (`Trabajador`, `Astromecánico`, `Combate`, `Protocolo`, `Lounge`) para calcular combinaciones óptimas de ingresos y bonos de emparejamiento.
4. **Paridad opcional en Android (`android/app/src/main/assets/index.html`):** agregar la calculadora de Crítico/Multi-Strike y el checklist de progresión si el usuario quiere llevar también esas pestañas al móvil, o importar/exportar `user_state.json` entre PC y teléfono.
5. **Icono personalizado para `.exe`:** agregar un `.ico` en `--icon` dentro de `build_exe.ps1` (actualmente usa el icono por defecto de PyInstaller).

---

## 6. Capturas para documentación (docs/screenshots/)

Se generan localmente y se usan en el README. No forman parte de la app:

- desktop-catalogo.png y desktop-ficha.png: app de escritorio ejecutada desde el código fuente.
- desktop-exe.png: el .exe empaquetado, para comprobar que las imágenes se resuelven dentro del bundle de PyInstaller.
- ndroid-catalogo.png y ndroid-ficha.png: index.html renderizado en Chrome headless con un AndroidBridge simulado que inyecta los JSON.