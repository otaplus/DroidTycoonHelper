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

1. **Costos e ingresos reales desde `droidarchives.co.uk`:** el sitio publica `https://droidarchives.co.uk/data/droids.json` con **costos, ingresos, tiempos de fabricación y precios de venta reales por cada variante** (`DEFAULT`, `GOLD`, `DIAMOND`, `RAINBOW`, `BESKAR`, `GALACTIC`, `STELLAR`, `KYBER`, `KYBER_*`, `SCOURGE`). Nuestro `base_cost` sigue siendo una **estimación** (ver sección 3). Migrar a esos valores reales es la mejora de datos más importante pendiente.
2. **Retratos por variante (color):** hoy hay una sola imagen por droid (variante Base). El mismo JSON del sitio expone `portraits.<VARIANTE>` para las 13 variantes: son ~1.500 archivos, así que habría que decidir compresión (WebP) y peso del APK antes de hacerlo.
3. **Ampliar Rebirths (10–50) y Super Rebirth (SRB) / Cristales Nova:** añadir ciclos y rutas adicionales en `data/progression.json` y un planificador de árbol de mejoras de Cristales Nova.
4. **Planificador de Base (Base Planner):** replicar en una pestaña dedicada la distribución de ranuras (`Trabajador`, `Astromecánico`, `Combate`, `Protocolo`, `Lounge`) para calcular combinaciones óptimas de ingresos y bonos de emparejamiento.
5. **Paridad opcional en Android (`android/app/src/main/assets/index.html`):** agregar la calculadora de Crítico/Multi-Strike y el checklist de progresión si el usuario quiere llevar también esas pestañas al móvil, o importar/exportar `user_state.json` entre PC y teléfono.
6. **Icono personalizado para `.exe`:** agregar un `.ico` en `--icon` dentro de `build_exe.ps1` (actualmente usa el icono por defecto de PyInstaller).

---

## 6. Capturas para documentación (docs/screenshots/)

Se generan localmente y se usan en el README. No forman parte de la app:

- desktop-catalogo.png y desktop-ficha.png: app de escritorio ejecutada desde el código fuente.
- desktop-exe.png: el .exe empaquetado, para comprobar que las imágenes se resuelven dentro del bundle de PyInstaller.
- android-catalogo.png y android-ficha.png: index.html renderizado en Chrome headless con un AndroidBridge simulado que inyecta los JSON.
---

## 7. Publicación de versiones y descargas (GitHub Releases)

Los usuarios finales **no** deben descargar el repositorio: bajan los binarios desde *Releases*. El README enlaza a:

- `https://github.com/otaplus/DroidTycoonHelper/releases/latest/download/DroidTycoonHelper.exe`
- `https://github.com/otaplus/DroidTycoonHelper/releases/latest/download/DroidTycoonCatalogo.apk`

La forma `/releases/latest/download/<nombre>` es estable: al publicar una versión nueva, los mismos enlaces sirven el archivo más reciente. **Mantén esos dos nombres de archivo** al adjuntar los binarios o los enlaces del README se romperán.

### Flujo para publicar una versión

1. Subir `versionName` y `versionCode` en `android/app/build.gradle.kts`.
2. Compilar: `build_exe.ps1` y `build_apk.ps1`.
3. Verificar: pruebas unitarias, abrir el `.exe` y abrir la ficha de un droid en ambos.
4. Commit y push de los binarios actualizados de `dist/` (están versionados a propósito para que el clon quede listo).
5. Crear etiqueta y release con los adjuntos:

```powershell
gh release create v1.0.0 --title "Droid Tycoon Helper 1.0.0" --target main `
  --notes "Notas de la version en espanol, con vinetas." `
  'dist\DroidTycoonHelper.exe' 'dist\DroidTycoonCatalogo.apk'
```

Los binarios van como **argumentos posicionales**: `gh` 2.106 no tiene la opción `--attach`. Después conviene comprobar que los enlaces responden:

```powershell
curl.exe -sIL https://github.com/otaplus/DroidTycoonHelper/releases/latest/download/DroidTycoonHelper.exe
```

Debe devolver `HTTP/2 200` y un `content-length` igual al tamaño del `.exe`.

Convención: etiqueta `vX.Y.Z`, título `Droid Tycoon Helper X.Y.Z` y notas en español. Para una versión siguiente usa `v1.1.0`, `v1.2.0`, etc.: los enlaces del README seguirán apuntando a la última.

---

## 8. Estado del repositorio y convenciones (para quien continúe)

### Estado actual

- **Remoto:** `https://github.com/otaplus/DroidTycoonHelper` (público). Rama principal: `main`.
- **Última versión publicada:** `v1.0.0` (12 de diciembre de 2026). Escritorio y APK comparten ese número.
- **Binarios versionados en `dist/`:** `DroidTycoonHelper.exe` (~26,2 MB, incluye retratos y Pillow) y `DroidTycoonCatalogo.apk` (~8,2 MB, `versionCode 1`).
- **Pruebas:** 7 en `tests/test_core.py`, incluida la cobertura de retratos de los 114 droids.
- **Estado funcional:** escritorio con catálogo + retratos + calculadoras + guía; Android con catálogo + retratos + guía de Rebirths. Ambos 100 % en español, con nombres de droids en inglés.

### Convenciones del proyecto

- Interfaz, etiquetas, mensajes de error y documentación **en español**; nombres propios de droids **siempre en inglés**.
- `data/` es la **fuente única de verdad** de los datos; no dupliques JSON en `android/` a mano (Gradle los copia).
- `android/app/src/main/assets/images/` es **generado**: se edita `data/images/` y se recompila.
- No borres `android/gradle.properties` (`android.overridePathCheck=true` existe por la `ñ` de la ruta).
- Commits en español, sin acentos y en imperativo (`Agrega…`, `Corrige…`, `Documenta…`).
- Si cambias el esquema de `droids.json` o `progression.json`, **incrementa `schema_version`** para que los usuarios reciban la migración automática.
- Las capturas de `docs/screenshots/` son solo documentación; se regeneran a mano.

### Cómo arrancar en una máquina nueva

```powershell
git clone https://github.com/otaplus/DroidTycoonHelper.git
cd DroidTycoonHelper
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py
```

Para Android hace falta JDK + Android SDK; ver sección 4.

### Limitaciones conocidas (no son errores nuevos)

- El progreso **no** se sincroniza entre escritorio (`%AppData%\DroidTycoonHelper\user_state.json`) y Android (`SharedPreferences`).
- Los binarios no están firmados: SmartScreen y el instalador de Android avisan.
- Los costos base de `droids.json` son estimaciones (ver sección 3 y la idea 1 de la sección 5).