# APK Forge Portable

A truly portable, single-file Windows desktop application for **APK decompilation (Smali & resources)**, **built-in Smali editing**, **recompilation**, and **APK signing/verification**, with an embedded **Java 17 JRE (`javax.*` modules + `keytool`)**, **Apktool**, and **uber-apk-signer** — no Java or Python installation required.

## Download (Single-File Portable EXE)
1. Download `ApkForgePortable.exe` from the **[Releases](https://github.com/zahidcataltas/ApkForge-Portable-/releases)** page.
2. Place it anywhere (Desktop, folder, or USB drive) and double-click to run.

## Features
- **Embedded JRE 17 (`javax.*` + `keytool`):** Minimal `jlink` OpenJDK 17 runtime (`java.xml`, `java.naming`, `java.management`, `jdk.crypto.ec`, `jdk.zipfs`) bundled directly inside the executable.
- **Bilingual UI (English default / Turkish):** Instant live language switcher in the top header bar (`English` / `Türkçe`), persisted automatically.
- **Decompile (APK → Smali):**
  - Full decompile (Smali + Resources + Manifest), Smali only (`--no-res`), or Resources only (`--no-src`)
  - Drag & drop APK support anywhere on the window
  - Configurable embedded JVM heap limit (`-Xmx`)
- **Built-in Smali Browser & Editor:**
  - Project tree view with real-time filename filtering
  - Smali & XML syntax highlighting with `Ctrl+S` save support
- **Build (Recompile) & Sign:**
  - Recompile edited projects back to APK (`apktool b`)
  - One-click automatic ZipAlign + signing right after build
  - Quick signing with embedded Debug Keystore or custom `.jks` / `.keystore` / `.p12`
  - APK signature verification (`--verify`)
  - Built-in **Keystore Generator** (2048-bit RSA `.jks` via embedded `keytool.exe`)

## Build from Source
Requirements: Windows 10/11, Python 3.11+ (`PySide6`, `pyinstaller`), JDK 17 (`jlink`).

1. Place `apktool.jar` and `uber-apk-signer.jar` into `tools/` and build `runtime/jre` with `jlink`.
2. Run the portable single-file packager:
```powershell
powershell -ExecutionPolicy Bypass -File .\build_portable.ps1
```

## License
Licensed under the [MIT License](LICENSE). See [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) for licenses of the open-source tools bundled in the portable release.
