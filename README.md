# APK Forge Portable

Tamamen kurulumsuz (portable), tek dosya `.exe` içinde gömülü **Java 17 (JRE + `javax.*` modülleri + `keytool`)**, **Apktool 3.0.3** ve **uber-apk-signer 1.3.0** barındıran Windows masaüstü APK Decompile / Smali / İmzalama uygulaması.

## İndirme (Hazır Tek Dosya Portable EXE)
Sistemde Java veya Python kurulu olmasına gerek yoktur:
1. Sağdaki **[Releases](https://github.com/zahidcataltas/ApkForge-Portable-/releases)** bölümünden `ApkForgePortable.exe` dosyasını indirin.
2. Herhangi bir klasöre, Masaüstüne veya USB belleğe koyup doğrudan çalıştırın.

## Özellikler
- **Gömülü JRE 17 (`javax.*` + `keytool` dahil):** `java.xml`, `java.naming`, `java.management`, `jdk.crypto.ec`, `jdk.zipfs` modülleriyle `jlink` üzerinden optimize edilmiş minimal runtime.
- **Decompile (APK → Smali):**
  - Tam decompile (Smali + Kaynaklar + Manifest), Sadece Smali (`--no-res`) veya Sadece Kaynaklar (`--no-src`)
  - Pencereye sürükle-bırak APK desteği
  - JVM bellek ayarı (`-Xmx`)
- **Dahili Smali Tarayıcı & Editör:**
  - Decompile edilen klasördeki `.smali` ve `.xml` dosyalarını ağaç yapısında gezme ve anlık filtreleme
  - Smali / XML sözdizimi renklendirme (syntax highlighting) ve `Ctrl+S` ile kaydetme
- **Derle (Build) & İmzala (Sign):**
  - Düzenlenen projeyi tekrar APK'ya derleme (`apktool b`)
  - Tek tıkla otomatik ZipAlign + İmzalama
  - Dahili Debug Keystore ile hızlı imzalama veya özel `.jks` / `.keystore` / `.p12` ile imzalama
  - İmza doğrulama (`--verify`)
  - Dahili **Keystore Oluşturucu** (gömülü `keytool.exe` ile 2048-bit RSA `.jks` üretir)

## Kaynaktan Derleme
Gereksinimler: Windows 10/11, Python 3.11+ (`PySide6`, `pyinstaller`), JDK 17 (`jlink`).

1. `tools/apktool.jar` ve `tools/uber-apk-signer.jar` dosyalarını `tools/` klasörüne yerleştirin ve `jlink` ile `runtime/jre` oluşturun.
2. Tek dosya portable `.exe` üretmek için:
```powershell
powershell -ExecutionPolicy Bypass -File .\build_portable.ps1
```

## Lisans
Bu proje [MIT Lisansı](LICENSE) ile lisanslanmıştır. Portable pakete gömülü üçüncü taraf açık kaynak bileşenlerin lisansları için [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) dosyasına bakın.
