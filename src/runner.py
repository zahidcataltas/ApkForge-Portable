import subprocess
from dataclasses import dataclass

from PySide6.QtCore import QThread, Signal

from i18n import Translator
from runtime_env import PortableEnvironment


@dataclass
class CommandStep:
    title: str
    args: list[str]
    cwd: str | None = None


class CommandWorker(QThread):
    log_line = Signal(str, str)  # (level, message)
    step_started = Signal(str)
    finished_all = Signal(bool, str)  # (success, summary)

    def __init__(
        self,
        env: PortableEnvironment,
        translator: Translator,
        steps: list[CommandStep],
        parent=None,
    ):
        super().__init__(parent)
        self.env = env
        self.i18n = translator
        self.steps = steps
        self._proc: subprocess.Popen | None = None
        self._cancelled = False

    def cancel(self):
        self._cancelled = True
        if self._proc and self._proc.poll() is None:
            try:
                self._proc.terminate()
            except Exception:
                pass

    def run(self):
        proc_env = self.env.subprocess_env()
        flags = self.env.creation_flags()

        for idx, step in enumerate(self.steps, start=1):
            if self._cancelled:
                self.finished_all.emit(False, self.i18n.tr("worker_cancelled"))
                return

            self.step_started.emit(f"[{idx}/{len(self.steps)}] {step.title}")
            self.log_line.emit("info", f"▶ {step.title}")
            cmd_preview = " ".join(f'"{a}"' if " " in a else a for a in step.args)
            self.log_line.emit("cmd", f"$ {cmd_preview}")

            try:
                self._proc = subprocess.Popen(
                    step.args,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    cwd=step.cwd,
                    env=proc_env,
                    creationflags=flags,
                )

                assert self._proc.stdout is not None
                for raw_line in self._proc.stdout:
                    line = raw_line.rstrip("\r\n")
                    if line:
                        lvl = "err" if ("Exception" in line or "ERROR" in line or "E:" in line) else "out"
                        self.log_line.emit(lvl, line)

                rc = self._proc.wait()
                self._proc = None

                if self._cancelled:
                    self.finished_all.emit(False, self.i18n.tr("worker_cancelled"))
                    return

                if rc != 0:
                    self.log_line.emit("err", self.i18n.tr("worker_step_err", rc=rc))
                    self.finished_all.emit(False, self.i18n.tr("worker_step_failed", title=step.title, rc=rc))
                    return

                self.log_line.emit("ok", self.i18n.tr("worker_step_done", title=step.title))

            except Exception as exc:
                err_msg = self.i18n.tr("worker_exec_err", exc=exc)
                self.log_line.emit("err", f"✖ {err_msg}")
                self.finished_all.emit(False, err_msg)
                return

        self.finished_all.emit(True, self.i18n.tr("worker_all_done"))
