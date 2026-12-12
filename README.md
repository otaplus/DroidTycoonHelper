# Droid Tycoon Helper

Aplicación compañera en español para **Star Wars: Droid Tycoon** (Fortnite Creative), inspirada en [Droid Archives](https://droidarchives.co.uk/).

## ⬇️ Descargar

**No necesitas descargar el repositorio.** Usa estos enlaces: llevan siempre a la **última versión publicada**.

| Plataforma | Descarga directa | Notas |
| --- | --- | --- |
| **Windows (PC)** | **[DroidTycoonHelper.exe](https://github.com/otaplus/DroidTycoonHelper/releases/latest/download/DroidTycoonHelper.exe)** | Portable: doble clic y listo, sin instalación |
| **Android** | **[DroidTycoonCatalogo.apk](https://github.com/otaplus/DroidTycoonHelper/releases/latest/download/DroidTycoonCatalogo.apk)** | Activa «Instalar apps de orígenes desconocidos» si el móvil lo pide |

[![Última versión](https://img.shields.io/github/v/release/otaplus/DroidTycoonHelper?label=versi%C3%B3n&color=38BDF8)](https://github.com/otaplus/DroidTycoonHelper/releases/latest)
[![Descargas](https://img.shields.io/github/downloads/otaplus/DroidTycoonHelper/total?label=descargas&color=22C55E)](https://github.com/otaplus/DroidTycoonHelper/releases)

> Si ya lo usabas, vuelve a [Releases](https://github.com/otaplus/DroidTycoonHelper/releases) para actualizar. Tu progreso se conserva.
>
> Los binarios no están firmados: Windows puede mostrar el aviso de SmartScreen («Más información» → «Ejecutar de todas formas») y Android puede pedir confirmación al instalar el APK. Es lo normal en una app de fans sin firma comercial.

---

Incluye dos formatos que se alimentan de los mismos archivos JSON:

| Formato | Archivo | Descripción |
| --- | --- | --- |
| Escritorio Windows | `dist/DroidTycoonHelper.exe` | App portable con catálogo, calculadoras de economía y guía de Rebirths |
| Android | `dist/DroidTycoonCatalogo.apk` | Catálogo y guía rápida, totalmente offline |

> **Idioma:** toda la interfaz está en español. Los nombres de los droids se mantienen siempre en inglés exactamente como aparecen en el juego (`MOUSE`, `PIT`, `GONK`, `R2-D2`, `C-3PO`, `CHOPPER`, `B2EMO`, …).

---

## Características

### Versión de escritorio (Windows)

- **Catálogo** de 114 droids y 28 fusiones, con buscador, filtros por categoría/rareza y ficha detallada.
- **Nombre y retrato de cada droid** en la lista del catálogo y en su ficha.
- **Calculadora de economía:** KPIs, multiplicador de ingresos, ingresos de Icónicos en `%/s`, ROI, Crítico y Multi-Strike.
- **Planificador de Rebirths** (niveles 1–9) con requisitos, costos, recompensas y consejos.
- **Guía de progresión** con checklist interactivo por fases y progreso global guardado.
- Ventana *siempre visible*, control de opacidad y **modo compacto**.
- Recarga manual de los JSON sin reiniciar la aplicación.

### Versión Android

- Catálogo y guía de Rebirths en una interfaz oscura optimizada para móvil.
- **Retrato de cada droid** en las tarjetas del catálogo y en su ficha, guardado como asset local.
- Funciona 100 % offline mediante `WebView` con los JSON e imágenes empaquetados como assets.
- Progreso guardado en `SharedPreferences` a través de un puente `@JavascriptInterface`.

<p align="center">
  <img src="docs/screenshots/android-catalogo.png" alt="Catálogo de droids con retratos" width="260">
  &nbsp;&nbsp;
  <img src="docs/screenshots/android-ficha.png" alt="Ficha de un droid con su retrato" width="260">
</p>

### Capturas de la versión de escritorio

![Catálogo de escritorio con retratos](docs/screenshots/desktop-catalogo.png)

![Ficha de escritorio con retrato](docs/screenshots/desktop-ficha.png)

---

## Requisitos

- **Python 3.14+** (probado con 3.14.7)
- **Dependencias de Python:** `customtkinter==6.0.0`, `pyinstaller==6.22.3`, `pillow==13.0.0` (`requirements.txt`)
- **Android:** JDK (Android Studio JBR), Android SDK con `platforms/android-37.0` y `build-tools/36.0.0`, Gradle 9.6.0

Instalación de dependencias:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## Uso

```powershell
# Ejecutar la app de escritorio en modo desarrollo
.\.venv\Scripts\python.exe main.py

# Ejecutar las pruebas unitarias
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

### Compilar

```powershell
# Ejecutable portable de Windows -> dist\DroidTycoonHelper.exe
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1

# APK de Android -> dist\DroidTycoonCatalogo.apk
powershell -ExecutionPolicy Bypass -File .\build_apk.ps1
```

> `android/gradle.properties` mantiene `android.overridePathCheck=true` porque la ruta del proyecto contiene la letra `ñ`. No elimines esa línea si el proyecto sigue en esa ruta.

---

## Imágenes de los droids

La carpeta `data/images/` contiene un retrato PNG por droid (256×256, fondo transparente), nombrado con el `id` de cada entrada de `data/droids.json` (por ejemplo `mouse.png`). Es la fuente única que consume la app Android: la tarea de Gradle `syncSharedGameData` la copia a `android/app/src/main/assets/images/` y la interfaz las muestra como miniatura en el catálogo y como imagen grande en la ficha.

Para regenerarlas o actualizarlas desde el sitio de referencia:

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\fetch_droid_images.ps1
```

El script empareja los 114 droids por nombre con `https://droidarchives.co.uk/data/droids.json` y descarga el retrato de la variante Base. Opciones útiles:

- `-Size 512` para más resolución (el APK crece en proporción).
- `-Force` para volver a descargar imágenes ya existentes.

> Las imágenes son obra de sus autores y se usan como referencia visual de un proyecto de fans sin ánimo de lucro. Fuente y créditos: [Droid Archives](https://droidarchives.co.uk/). Las usan **las dos aplicaciones**: el escritorio las empaqueta en el `.exe` (vía `DroidTycoonHelper.spec`) y el APK las copia a sus assets con Gradle.

---

## Estructura del proyecto

```text
├── main.py                    # Entrada Windows (DPI awareness + DroidTycoonApp)
├── requirements.txt
├── build_exe.ps1              # Compila dist/DroidTycoonHelper.exe
├── build_apk.ps1              # Compila dist/DroidTycoonCatalogo.apk con Gradle
├── DroidTycoonHelper.spec     # Especificación de PyInstaller
├── contexto.md                # Documentación técnica detallada del proyecto
├── data/                      # ÚNICA FUENTE DE VERDAD (compartida PC + Android)
│   ├── droids.json            # 114 droids, 28 fusiones, 6 variantes
│   ├── progression.json       # Rebirths 1-9, checklist, tips
│   └── images/                # 114 retratos PNG (las usan escritorio y Android)
├── tools/
│   └── fetch_droid_images.ps1 # Descarga y optimiza las imágenes de los droids
├── src/
│   ├── paths.py               # Rutas dev/frozen y migración de esquema
│   ├── models.py              # Dataclasses y formateadores
│   ├── data_loader.py         # Lectura y validación de JSON
│   ├── state_manager.py       # Persistencia atómica del progreso
│   ├── economy.py             # Economía, ROI, Rebirths, Crítico/Multi-Strike
│   ├── images.py              # Resolución de la carpeta data/images
│   └── ui/                    # theme, app, droid_images, catalog_tab, calculator_tab, guide_tab
├── tests/
│   └── test_core.py           # Pruebas unitarias (unittest)
├── android/                   # Proyecto Android nativo (Java + WebView offline)
│   └── app/src/main/
│       ├── java/…/MainActivity.java
│       ├── assets/            # index.html + JSON sincronizados por Gradle
│       └── res/
├── docs/screenshots/          # Capturas usadas en este README
└── dist/                      # Binarios compilados listos para usar
```

---

## Datos

- `data/droids.json` (`schema_version: 2`): 114 droids verificados contra `#/droids` y 28 fusiones contra `#/fusion-lab`.
- `data/progression.json` (`schema_version: 1`): niveles de Rebirth 1–9, 4 fases de checklist y consejos rápidos.
- El progreso del usuario se guarda en `%AppData%\DroidTycoonHelper\user_state.json` (Windows) y en `SharedPreferences` (Android).

> **Importante:** si modificas `droids.json` o `progression.json`, incrementa `"schema_version"`. Así los usuarios que ya ejecutaron el `.exe` reciben la actualización automáticamente (con respaldo `.vX.bak.json`).

---

## Créditos y aviso

- Datos contrastados con [Droid Archives](https://droidarchives.co.uk/), sitio comunitario no oficial.
- Proyecto de fans sin relación con Epic Games ni con Lucasfilm. *Star Wars* es una marca de Lucasfilm Ltd.
- Desarrollado por [otaplus](https://github.com/otaplus).
