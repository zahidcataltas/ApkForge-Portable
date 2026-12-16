import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class PortableEnvironment:
    base_dir: Path       # Where the executable / portable data lives
    bundle_dir: Path     # Where embedded runtime/ and tools/ live (_MEIPASS in onefile)
    java_exe: Path
    keytool_exe: Path
    apktool_jar: Path
    signer_jar: Path
    workspace_dir: Path
    keystores_dir: Path
    settings_path: Path

    @classmethod
    def detect(cls) -> "PortableEnvironment":
        if getattr(sys, "frozen", False):
            exe_dir = Path(sys.executable).resolve().parent
            meipass = Path(getattr(sys, "_MEIPASS", exe_dir))
            if (meipass / "runtime" / "jre").is_dir():
                bundle_dir = meipass
            else:
                bundle_dir = exe_dir
            base_dir = exe_dir
            data_root = base_dir / "ApkForge_Data"
        else:
            base_dir = Path(__file__).resolve().parent.parent
            bundle_dir = base_dir
            data_root = base_dir

        jre_bin = bundle_dir / "runtime" / "jre" / "bin"
        java_exe = jre_bin / ("java.exe" if os.name == "nt" else "java")
        keytool_exe = jre_bin / ("keytool.exe" if os.name == "nt" else "keytool")
        tools_dir = bundle_dir / "tools"
        apktool_jar = tools_dir / "apktool.jar"
        signer_jar = tools_dir / "uber-apk-signer.jar"
        workspace_dir = data_root / "workspace"
        keystores_dir = data_root / "keystores"
        settings_path = data_root / "settings.json"

        workspace_dir.mkdir(parents=True, exist_ok=True)
        keystores_dir.mkdir(parents=True, exist_ok=True)

        return cls(
            base_dir=base_dir,
            bundle_dir=bundle_dir,
            java_exe=java_exe,
            keytool_exe=keytool_exe,
            apktool_jar=apktool_jar,
            signer_jar=signer_jar,
            workspace_dir=workspace_dir,
            keystores_dir=keystores_dir,
            settings_path=settings_path,
        )

    def missing_components(self) -> list[str]:
        missing = []
        if not self.java_exe.is_file():
            missing.append(f"Embedded JRE not found: {self.java_exe}")
        if not self.apktool_jar.is_file():
            missing.append(f"Apktool not found: {self.apktool_jar}")
        if not self.signer_jar.is_file():
            missing.append(f"APK Signer not found: {self.signer_jar}")
        return missing

    def subprocess_env(self) -> dict[str, str]:
        """Force all child tools to use the embedded JRE."""
        env = os.environ.copy()
        jre_home = str(self.java_exe.parent.parent)
        jre_bin = str(self.java_exe.parent)
        env["JAVA_HOME"] = jre_home
        env["PATH"] = jre_bin + os.pathsep + env.get("PATH", "")
        return env

    @staticmethod
    def creation_flags() -> int:
        if os.name == "nt":
            return subprocess.CREATE_NO_WINDOW
        return 0

    def probe_versions(self) -> dict[str, str]:
        results = {"java": "N/A", "apktool": "N/A", "signer": "N/A"}
        flags = self.creation_flags()
        env = self.subprocess_env()

        if self.java_exe.is_file():
            try:
                p = subprocess.run(
                    [str(self.java_exe), "-version"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    creationflags=flags,
                    env=env,
                )
                first = (p.stderr or p.stdout).strip().splitlines()
                results["java"] = first[0] if first else "JRE 17"
            except Exception:
                results["java"] = "Error"

        if self.java_exe.is_file() and self.apktool_jar.is_file():
            try:
                p = subprocess.run(
                    [str(self.java_exe), "-jar", str(self.apktool_jar), "--version"],
                    capture_output=True,
                    text=True,
                    timeout=15,
                    creationflags=flags,
                    env=env,
                )
                out = (p.stdout or p.stderr).strip().splitlines()
                results["apktool"] = out[0] if out else "Ready"
            except Exception:
                results["apktool"] = "Error"

        if self.java_exe.is_file() and self.signer_jar.is_file():
            try:
                p = subprocess.run(
                    [str(self.java_exe), "-jar", str(self.signer_jar), "--version"],
                    capture_output=True,
                    text=True,
                    timeout=15,
                    creationflags=flags,
                    env=env,
                )
                out = (p.stdout or p.stderr).strip().splitlines()
                results["signer"] = out[0].replace("Version:", "").strip() if out else "Ready"
            except Exception:
                results["signer"] = "Error"

        return results
