import subprocess
from pathlib import Path

from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from i18n import Translator
from runtime_env import PortableEnvironment


class KeystoreDialog(QDialog):
    """Creates a new JKS keystore using the embedded JRE keytool."""

    def __init__(self, env: PortableEnvironment, translator: Translator, parent=None):
        super().__init__(parent)
        self.env = env
        self.i18n = translator
        self.created_path: Path | None = None
        self.created_alias: str = ""
        self.created_store_pass: str = ""
        self.created_key_pass: str = ""

        self.setWindowTitle(self.i18n.tr("ks_dlg_title"))
        self.setMinimumWidth(480)
        self._build_ui()

    def _build_ui(self):
        t = self.i18n.tr
        layout = QVBoxLayout(self)
        form = QFormLayout()

        default_ks = str(self.env.keystores_dir / "release.jks")
        self.path_edit = QLineEdit(default_ks)
        browse_btn = QPushButton(t("btn_browse"))
        browse_btn.clicked.connect(self._browse_save)
        path_row = QHBoxLayout()
        path_row.addWidget(self.path_edit)
        path_row.addWidget(browse_btn)
        form.addRow(t("ks_dlg_file"), path_row)

        self.alias_edit = QLineEdit("apkforge_key")
        form.addRow(t("ks_dlg_alias"), self.alias_edit)

        self.store_pass_edit = QLineEdit()
        self.store_pass_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.store_pass_edit.setPlaceholderText(t("ks_dlg_store_pass_ph"))
        form.addRow(t("ks_dlg_store_pass"), self.store_pass_edit)

        self.key_pass_edit = QLineEdit()
        self.key_pass_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.key_pass_edit.setPlaceholderText(t("ks_dlg_key_pass_ph"))
        form.addRow(t("ks_dlg_key_pass"), self.key_pass_edit)

        self.cn_edit = QLineEdit("ApkForge User")
        form.addRow(t("ks_dlg_cn"), self.cn_edit)

        self.validity_spin = QSpinBox()
        self.validity_spin.setRange(365, 36500)
        self.validity_spin.setValue(10000)
        self.validity_spin.setSuffix(t("ks_dlg_days"))
        form.addRow(t("ks_dlg_validity"), self.validity_spin)

        layout.addLayout(form)

        note = QLabel(t("ks_dlg_note"))
        note.setStyleSheet("color: #A6ADC8; font-size: 11px;")
        layout.addWidget(note)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton(t("ks_dlg_cancel"))
        cancel_btn.clicked.connect(self.reject)
        create_btn = QPushButton(t("ks_dlg_create"))
        create_btn.setObjectName("PrimaryBtn")
        create_btn.clicked.connect(self._create_keystore)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(create_btn)
        layout.addLayout(btn_row)

    def _browse_save(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            self.i18n.tr("ks_dlg_save_title"),
            self.path_edit.text(),
            "Java Keystore (*.jks *.keystore);;All Files (*)",
        )
        if path:
            self.path_edit.setText(path)

    def _create_keystore(self):
        t = self.i18n.tr
        ks_path = Path(self.path_edit.text().strip())
        alias = self.alias_edit.text().strip()
        store_pass = self.store_pass_edit.text()
        key_pass = self.key_pass_edit.text() or store_pass
        cn = self.cn_edit.text().strip() or "ApkForge"
        validity = str(self.validity_spin.value())

        if not self.env.keytool_exe.is_file():
            QMessageBox.critical(self, t("err_title"), t("ks_err_no_keytool", path=self.env.keytool_exe))
            return
        if not alias:
            QMessageBox.warning(self, t("msg_cred_missing_title"), t("ks_err_empty_alias"))
            return
        if len(store_pass) < 6 or len(key_pass) < 6:
            QMessageBox.warning(self, t("err_weak_pass"), t("ks_err_short_pass"))
            return
        if ks_path.exists():
            reply = QMessageBox.question(
                self,
                t("ks_exists_title"),
                t("ks_exists_body", name=ks_path.name),
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
            try:
                ks_path.unlink()
            except Exception as exc:
                QMessageBox.critical(self, t("err_title"), t("ks_err_delete", exc=exc))
                return

        ks_path.parent.mkdir(parents=True, exist_ok=True)
        dname = f"CN={cn}, OU=Mobile, O=ApkForge, L=Istanbul, C=TR"
        cmd = [
            str(self.env.keytool_exe),
            "-genkeypair",
            "-v",
            "-keystore",
            str(ks_path),
            "-storetype",
            "JKS",
            "-keyalg",
            "RSA",
            "-keysize",
            "2048",
            "-validity",
            validity,
            "-alias",
            alias,
            "-storepass",
            store_pass,
            "-keypass",
            key_pass,
            "-dname",
            dname,
        ]

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                env=self.env.subprocess_env(),
                creationflags=self.env.creation_flags(),
            )
            if proc.returncode != 0:
                QMessageBox.critical(
                    self,
                    t("ks_err_create_title"),
                    (proc.stderr or proc.stdout or "Unknown error").strip(),
                )
                return
        except Exception as exc:
            QMessageBox.critical(self, t("err_title"), t("ks_err_run", exc=exc))
            return

        self.created_path = ks_path
        self.created_alias = alias
        self.created_store_pass = store_pass
        self.created_key_pass = key_pass
        QMessageBox.information(self, t("ks_ok_title"), t("ks_ok_body", path=ks_path))
        self.accept()
