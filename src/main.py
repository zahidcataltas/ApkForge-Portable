import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QAction, QColor, QDragEnterEvent, QDropEvent, QKeySequence, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSplitter,
    QStatusBar,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from i18n import Translator
from keystore_dialog import KeystoreDialog
from runner import CommandStep, CommandWorker
from runtime_env import PortableEnvironment
from smali_highlighter import SmaliXmlHighlighter
from theme import DARK_STYLESHEET


class EnvProbeThread(QThread):
    probed = Signal(dict)

    def __init__(self, env: PortableEnvironment, parent=None):
        super().__init__(parent)
        self.env = env

    def run(self):
        self.probed.emit(self.env.probe_versions())


class ApkForgeWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.env = PortableEnvironment.detect()
        self.i18n = Translator(self.env.settings_path)
        self.worker: CommandWorker | None = None
        self.current_edit_file: Path | None = None
        self._last_decompile_dir: Path | None = None
        self._last_probe_info: dict | None = None
        self._last_file_count: int = 0

        self.resize(1160, 780)
        self.setMinimumSize(940, 640)
        self.setAcceptDrops(True)

        self._build_ui()
        self._retranslate_ui()
        self._check_environment()

    # ------------------------------------------------------------------
    # Drag & Drop APK anywhere on the window
    # ------------------------------------------------------------------
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.toLocalFile().lower().endswith(".apk"):
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event: QDropEvent):
        for url in event.mimeData().urls():
            path = Path(url.toLocalFile())
            if path.suffix.lower() == ".apk" and path.is_file():
                self._set_decompile_apk(path)
                self.sign_apk_edit.setText(str(path))
                self._log("info", self.i18n.tr("log_drop_apk", path=path))
                break

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Header Bar
        header = QFrame()
        header.setObjectName("HeaderBar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 12, 18, 12)
        header_layout.setSpacing(12)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("AppTitle")
        self.sub_lbl = QLabel()
        self.sub_lbl.setObjectName("AppSubtitle")
        title_col.addWidget(self.title_lbl)
        title_col.addWidget(self.sub_lbl)

        self.env_pill = QLabel()
        self.env_pill.setObjectName("StatusPillOk")

        self.lang_lbl = QLabel()
        self.lang_combo = QComboBox()
        self.lang_combo.addItem("English", "en")
        self.lang_combo.addItem("Türkçe", "tr")
        idx = self.lang_combo.findData(self.i18n.lang)
        if idx >= 0:
            self.lang_combo.setCurrentIndex(idx)
        self.lang_combo.setFixedWidth(100)
        self.lang_combo.currentIndexChanged.connect(self._on_language_changed)

        header_layout.addLayout(title_col)
        header_layout.addStretch()
        header_layout.addWidget(self.env_pill)
        header_layout.addWidget(self.lang_lbl)
        header_layout.addWidget(self.lang_combo)
        root_layout.addWidget(header)

        # Main Vertical Splitter
        main_splitter = QSplitter(Qt.Orientation.Vertical)
        main_splitter.setContentsMargins(14, 12, 14, 10)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_decompile_tab(), "")
        self.tabs.addTab(self._build_smali_tab(), "")
        self.tabs.addTab(self._build_build_sign_tab(), "")
        main_splitter.addWidget(self.tabs)

        # Bottom Console Panel
        console_panel = self._build_console_panel()
        main_splitter.addWidget(console_panel)
        main_splitter.setStretchFactor(0, 3)
        main_splitter.setStretchFactor(1, 1)
        main_splitter.setSizes([520, 190])

        root_layout.addWidget(main_splitter, 1)

        # Status Bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        # Shortcut Ctrl+S for Smali editor
        save_action = QAction(self)
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self._save_current_smali)
        self.addAction(save_action)

    # ------------------------------------------------------------------
    # Tab 1: Decompile (APK -> Smali)
    # ------------------------------------------------------------------
    def _build_decompile_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        self.dec_io_group = QGroupBox()
        io_form = QFormLayout(self.dec_io_group)
        io_form.setSpacing(10)

        self.lbl_dec_src_apk = QLabel()
        self.dec_apk_edit = QLineEdit()
        self.btn_dec_apk = QPushButton()
        self.btn_dec_apk.clicked.connect(self._browse_decompile_apk)
        apk_row = QHBoxLayout()
        apk_row.addWidget(self.dec_apk_edit)
        apk_row.addWidget(self.btn_dec_apk)
        io_form.addRow(self.lbl_dec_src_apk, apk_row)

        self.lbl_dec_out_dir = QLabel()
        self.dec_out_edit = QLineEdit()
        self.dec_out_edit.setPlaceholderText(str(self.env.workspace_dir / "<apk_name>"))
        self.btn_dec_out = QPushButton()
        self.btn_dec_out.clicked.connect(self._browse_decompile_out)
        out_row = QHBoxLayout()
        out_row.addWidget(self.dec_out_edit)
        out_row.addWidget(self.btn_dec_out)
        io_form.addRow(self.lbl_dec_out_dir, out_row)

        layout.addWidget(self.dec_io_group)

        self.dec_opt_group = QGroupBox()
        opt_layout = QVBoxLayout(self.dec_opt_group)
        opt_layout.setSpacing(10)

        mode_row = QHBoxLayout()
        self.mode_full_rb = QRadioButton()
        self.mode_smali_rb = QRadioButton()
        self.mode_res_rb = QRadioButton()
        self.mode_full_rb.setChecked(True)
        mode_row.addWidget(self.mode_full_rb)
        mode_row.addWidget(self.mode_smali_rb)
        mode_row.addWidget(self.mode_res_rb)
        mode_row.addStretch()
        opt_layout.addLayout(mode_row)

        flags_row = QHBoxLayout()
        self.chk_force = QCheckBox()
        self.chk_force.setChecked(True)
        self.chk_keep_broken = QCheckBox()
        self.chk_no_debug = QCheckBox()
        flags_row.addWidget(self.chk_force)
        flags_row.addWidget(self.chk_keep_broken)
        flags_row.addWidget(self.chk_no_debug)
        flags_row.addStretch()
        opt_layout.addLayout(flags_row)

        heap_row = QHBoxLayout()
        self.lbl_heap = QLabel()
        heap_row.addWidget(self.lbl_heap)
        self.heap_combo = QComboBox()
        self.heap_combo.addItems(["1024m", "2048m", "4096m"])
        self.heap_combo.setCurrentText("2048m")
        self.heap_combo.setFixedWidth(120)
        heap_row.addWidget(self.heap_combo)
        heap_row.addStretch()
        opt_layout.addLayout(heap_row)

        layout.addWidget(self.dec_opt_group)

        btn_row = QHBoxLayout()
        self.btn_decompile = QPushButton()
        self.btn_decompile.setObjectName("PrimaryBtn")
        self.btn_decompile.clicked.connect(self._run_decompile)

        self.btn_open_dec_dir = QPushButton()
        self.btn_open_dec_dir.clicked.connect(self._open_decompile_folder)

        self.btn_goto_smali = QPushButton()
        self.btn_goto_smali.clicked.connect(self._open_in_smali_browser)

        btn_row.addWidget(self.btn_decompile)
        btn_row.addWidget(self.btn_open_dec_dir)
        btn_row.addWidget(self.btn_goto_smali)
        btn_row.addStretch()
        layout.addLayout(btn_row)
        layout.addStretch()
        return tab

    # ------------------------------------------------------------------
    # Tab 2: Smali Browser & Editor
    # ------------------------------------------------------------------
    def _build_smali_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        top_bar = QHBoxLayout()
        self.lbl_smali_proj = QLabel()
        self.smali_root_edit = QLineEdit()
        self.btn_load_proj = QPushButton()
        self.btn_load_proj.clicked.connect(self._browse_smali_project)
        self.btn_refresh = QPushButton()
        self.btn_refresh.clicked.connect(lambda: self._load_smali_tree(self.smali_root_edit.text().strip()))

        top_bar.addWidget(self.lbl_smali_proj)
        top_bar.addWidget(self.smali_root_edit, 2)
        top_bar.addWidget(self.btn_load_proj)
        top_bar.addWidget(self.btn_refresh)
        layout.addLayout(top_bar)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(6)

        filter_row = QHBoxLayout()
        self.smali_filter_edit = QLineEdit()
        self.smali_filter_edit.textChanged.connect(self._filter_smali_tree)
        self.chk_only_smali = QCheckBox()
        self.chk_only_smali.setChecked(True)
        self.chk_only_smali.toggled.connect(
            lambda: self._load_smali_tree(self.smali_root_edit.text().strip())
        )
        filter_row.addWidget(self.smali_filter_edit)
        filter_row.addWidget(self.chk_only_smali)
        left_layout.addLayout(filter_row)

        self.smali_tree = QTreeWidget()
        self.smali_tree.setHeaderLabels(["File / Folder"])
        self.smali_tree.itemClicked.connect(self._on_tree_item_clicked)
        left_layout.addWidget(self.smali_tree)

        self.smali_count_lbl = QLabel()
        self.smali_count_lbl.setStyleSheet("color: #A6ADC8; font-size: 11px;")
        left_layout.addWidget(self.smali_count_lbl)

        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(6)

        editor_bar = QHBoxLayout()
        self.editor_file_lbl = QLabel()
        self.editor_file_lbl.setStyleSheet("color: #89B4FA; font-weight: 600;")
        self.btn_save_smali = QPushButton()
        self.btn_save_smali.setObjectName("SuccessBtn")
        self.btn_save_smali.setEnabled(False)
        self.btn_save_smali.clicked.connect(self._save_current_smali)
        editor_bar.addWidget(self.editor_file_lbl, 1)
        editor_bar.addWidget(self.btn_save_smali)
        right_layout.addLayout(editor_bar)

        self.code_editor = QPlainTextEdit()
        self.code_editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.highlighter = SmaliXmlHighlighter(self.code_editor.document())
        right_layout.addWidget(self.code_editor)

        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([340, 760])
        layout.addWidget(splitter, 1)
        return tab

    # ------------------------------------------------------------------
    # Tab 3: Build (Recompile) & Sign (ZipAlign + APK Signer)
    # ------------------------------------------------------------------
    def _build_build_sign_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        self.build_group = QGroupBox()
        build_form = QFormLayout(self.build_group)
        build_form.setSpacing(8)

        self.lbl_build_src = QLabel()
        self.build_src_edit = QLineEdit()
        self.btn_build_src = QPushButton()
        self.btn_build_src.clicked.connect(self._browse_build_src)
        bsrc_row = QHBoxLayout()
        bsrc_row.addWidget(self.build_src_edit)
        bsrc_row.addWidget(self.btn_build_src)
        build_form.addRow(self.lbl_build_src, bsrc_row)

        self.lbl_build_out = QLabel()
        self.build_out_edit = QLineEdit()
        self.btn_build_out = QPushButton()
        self.btn_build_out.clicked.connect(self._browse_build_out)
        bout_row = QHBoxLayout()
        bout_row.addWidget(self.build_out_edit)
        bout_row.addWidget(self.btn_build_out)
        build_form.addRow(self.lbl_build_out, bout_row)

        build_act_row = QHBoxLayout()
        self.chk_auto_sign = QCheckBox()
        self.chk_auto_sign.setChecked(True)
        self.btn_build = QPushButton()
        self.btn_build.setObjectName("PrimaryBtn")
        self.btn_build.clicked.connect(self._run_build)
        build_act_row.addWidget(self.chk_auto_sign)
        build_act_row.addStretch()
        build_act_row.addWidget(self.btn_build)
        build_form.addRow("", build_act_row)

        layout.addWidget(self.build_group)

        self.sign_group = QGroupBox()
        sign_layout = QVBoxLayout(self.sign_group)
        sign_layout.setSpacing(10)

        sign_form = QFormLayout()
        sign_form.setSpacing(8)

        self.lbl_target_apk = QLabel()
        self.sign_apk_edit = QLineEdit()
        self.btn_sign_apk = QPushButton()
        self.btn_sign_apk.clicked.connect(self._browse_sign_apk)
        sapk_row = QHBoxLayout()
        sapk_row.addWidget(self.sign_apk_edit)
        sapk_row.addWidget(self.btn_sign_apk)
        sign_form.addRow(self.lbl_target_apk, sapk_row)

        self.lbl_sign_mode = QLabel()
        mode_row = QHBoxLayout()
        self.sign_debug_rb = QRadioButton()
        self.sign_custom_rb = QRadioButton()
        self.sign_debug_rb.setChecked(True)
        self.sign_custom_rb.toggled.connect(self._toggle_custom_keystore_fields)
        mode_row.addWidget(self.sign_debug_rb)
        mode_row.addWidget(self.sign_custom_rb)
        mode_row.addStretch()
        sign_form.addRow(self.lbl_sign_mode, mode_row)

        self.ks_widget = QWidget()
        ks_form = QFormLayout(self.ks_widget)
        ks_form.setContentsMargins(0, 4, 0, 0)
        ks_form.setSpacing(8)

        self.lbl_ks_file = QLabel()
        self.ks_path_edit = QLineEdit()
        self.btn_ks_browse = QPushButton()
        self.btn_ks_browse.clicked.connect(self._browse_keystore)
        self.btn_ks_new = QPushButton()
        self.btn_ks_new.clicked.connect(self._open_new_keystore_dialog)
        ks_row = QHBoxLayout()
        ks_row.addWidget(self.ks_path_edit)
        ks_row.addWidget(self.btn_ks_browse)
        ks_row.addWidget(self.btn_ks_new)
        ks_form.addRow(self.lbl_ks_file, ks_row)

        self.lbl_ks_creds = QLabel()
        cred_row = QHBoxLayout()
        self.ks_alias_edit = QLineEdit()
        self.ks_store_pass = QLineEdit()
        self.ks_store_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.ks_key_pass = QLineEdit()
        self.ks_key_pass.setEchoMode(QLineEdit.EchoMode.Password)
        cred_row.addWidget(self.ks_alias_edit)
        cred_row.addWidget(self.ks_store_pass)
        cred_row.addWidget(self.ks_key_pass)
        ks_form.addRow(self.lbl_ks_creds, cred_row)

        self.ks_widget.setVisible(False)
        sign_layout.addLayout(sign_form)
        sign_layout.addWidget(self.ks_widget)

        sign_opt_row = QHBoxLayout()
        self.chk_sign_overwrite = QCheckBox()
        self.chk_sign_overwrite.setChecked(False)
        sign_opt_row.addWidget(self.chk_sign_overwrite)
        sign_opt_row.addStretch()

        self.btn_verify = QPushButton()
        self.btn_verify.clicked.connect(self._run_verify)

        self.btn_sign = QPushButton()
        self.btn_sign.setObjectName("SuccessBtn")
        self.btn_sign.clicked.connect(self._run_sign)

        sign_opt_row.addWidget(self.btn_verify)
        sign_opt_row.addWidget(self.btn_sign)
        sign_layout.addLayout(sign_opt_row)

        layout.addWidget(self.sign_group)
        layout.addStretch()
        return tab

    # ------------------------------------------------------------------
    # Bottom Live Console
    # ------------------------------------------------------------------
    def _build_console_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(6)

        bar = QHBoxLayout()
        self.lbl_console = QLabel()
        self.lbl_console.setStyleSheet("font-weight: 600; color: #89B4FA;")

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedWidth(200)
        self.progress_bar.setTextVisible(False)

        self.btn_cancel = QPushButton()
        self.btn_cancel.setObjectName("DangerBtn")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self._cancel_worker)

        self.btn_clear = QPushButton()
        self.btn_clear.clicked.connect(lambda: self.console.clear())

        bar.addWidget(self.lbl_console)
        bar.addStretch()
        bar.addWidget(self.progress_bar)
        bar.addWidget(self.btn_cancel)
        bar.addWidget(self.btn_clear)
        layout.addLayout(bar)

        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        layout.addWidget(self.console)
        return panel

    # ------------------------------------------------------------------
    # Live Language Switching (EN default / TR local)
    # ------------------------------------------------------------------
    def _on_language_changed(self):
        lang = self.lang_combo.currentData()
        if lang and lang != self.i18n.lang:
            self.i18n.set_language(lang)
            self._retranslate_ui()

    def _retranslate_ui(self):
        t = self.i18n.tr
        self.setWindowTitle(t("window_title"))
        self.title_lbl.setText(t("app_title"))
        self.sub_lbl.setText(t("app_subtitle"))
        self.lang_lbl.setText(t("lang_label"))

        if self._last_probe_info:
            self.env_pill.setText(
                t(
                    "env_ready_pill",
                    apktool=self._last_probe_info.get("apktool", "?"),
                    signer=self._last_probe_info.get("signer", "?"),
                )
            )
        elif self.env.missing_components():
            self.env_pill.setText(t("env_missing"))
        else:
            self.env_pill.setText(t("env_checking"))

        self.tabs.setTabText(0, t("tab_decompile"))
        self.tabs.setTabText(1, t("tab_smali"))
        self.tabs.setTabText(2, t("tab_build_sign"))

        # Tab 1
        self.dec_io_group.setTitle(t("dec_io_group"))
        self.lbl_dec_src_apk.setText(t("dec_src_apk"))
        self.dec_apk_edit.setPlaceholderText(t("dec_apk_ph"))
        self.btn_dec_apk.setText(t("btn_select_apk"))
        self.lbl_dec_out_dir.setText(t("dec_out_dir"))
        self.btn_dec_out.setText(t("btn_select_folder"))
        self.dec_opt_group.setTitle(t("dec_opt_group"))
        self.mode_full_rb.setText(t("mode_full"))
        self.mode_smali_rb.setText(t("mode_smali"))
        self.mode_res_rb.setText(t("mode_res"))
        self.chk_force.setText(t("chk_force"))
        self.chk_keep_broken.setText(t("chk_keep_broken"))
        self.chk_no_debug.setText(t("chk_no_debug"))
        self.lbl_heap.setText(t("lbl_heap"))
        self.btn_decompile.setText(t("btn_decompile"))
        self.btn_open_dec_dir.setText(t("btn_open_out"))
        self.btn_goto_smali.setText(t("btn_goto_smali"))

        # Tab 2
        self.lbl_smali_proj.setText(t("lbl_project"))
        self.smali_root_edit.setPlaceholderText(t("smali_root_ph"))
        self.btn_load_proj.setText(t("btn_open_folder"))
        self.btn_refresh.setText(t("btn_refresh"))
        self.smali_filter_edit.setPlaceholderText(t("smali_filter_ph"))
        self.chk_only_smali.setText(t("chk_only_smali"))
        self.smali_tree.setHeaderLabels(["Dosya / Klasör" if self.i18n.lang == "tr" else "File / Folder"])
        self.smali_count_lbl.setText(t("lbl_files_loaded", count=self._last_file_count))
        if not self.current_edit_file:
            self.editor_file_lbl.setText(t("lbl_no_file"))
        self.btn_save_smali.setText(t("btn_save"))
        self.code_editor.setPlaceholderText(t("editor_ph"))

        # Tab 3
        self.build_group.setTitle(t("build_group"))
        self.lbl_build_src.setText(t("lbl_proj_folder"))
        self.build_src_edit.setPlaceholderText(t("smali_root_ph"))
        self.btn_build_src.setText(t("btn_select_folder"))
        self.lbl_build_out.setText(t("lbl_out_apk"))
        self.build_out_edit.setPlaceholderText(t("build_out_ph"))
        self.btn_build_out.setText(t("btn_save_as"))
        self.chk_auto_sign.setText(t("chk_auto_sign"))
        self.btn_build.setText(t("btn_build"))

        self.sign_group.setTitle(t("sign_group"))
        self.lbl_target_apk.setText(t("lbl_target_apk"))
        self.sign_apk_edit.setPlaceholderText(t("sign_apk_ph"))
        self.btn_sign_apk.setText(t("btn_select_apk"))
        self.lbl_sign_mode.setText(t("lbl_sign_mode"))
        self.sign_debug_rb.setText(t("rb_debug_sign"))
        self.sign_custom_rb.setText(t("rb_custom_sign"))
        self.lbl_ks_file.setText(t("lbl_ks_file"))
        self.ks_path_edit.setPlaceholderText(t("ks_path_ph"))
        self.btn_ks_browse.setText(t("btn_browse"))
        self.btn_ks_new.setText(t("btn_new_ks"))
        self.lbl_ks_creds.setText(t("lbl_ks_creds"))
        self.ks_alias_edit.setPlaceholderText(t("ks_alias_ph"))
        self.ks_store_pass.setPlaceholderText(t("ks_store_pass_ph"))
        self.ks_key_pass.setPlaceholderText(t("ks_key_pass_ph"))
        self.chk_sign_overwrite.setText(t("chk_sign_overwrite"))
        self.btn_verify.setText(t("btn_verify"))
        self.btn_sign.setText(t("btn_sign"))

        # Console & Status
        self.lbl_console.setText(t("lbl_console"))
        self.btn_cancel.setText(t("btn_cancel"))
        self.btn_clear.setText(t("btn_clear"))
        self.status_bar.showMessage(t("status_portable_dir", path=self.env.base_dir))

    # ------------------------------------------------------------------
    # Environment Check
    # ------------------------------------------------------------------
    def _check_environment(self):
        missing = self.env.missing_components()
        if missing:
            self.env_pill.setText(self.i18n.tr("env_missing"))
            self.env_pill.setObjectName("StatusPillErr")
            self.env_pill.style().polish(self.env_pill)
            for m in missing:
                self._log("err", m)
            return

        self._probe_thread = EnvProbeThread(self.env, self)
        self._probe_thread.probed.connect(self._on_env_probed)
        self._probe_thread.start()

    def _on_env_probed(self, info: dict):
        self._last_probe_info = info
        apk_v = info.get("apktool", "?")
        sig_v = info.get("signer", "?")
        self.env_pill.setText(self.i18n.tr("env_ready_pill", apktool=apk_v, signer=sig_v))
        self.env_pill.setObjectName("StatusPillOk")
        self.env_pill.style().polish(self.env_pill)
        self._log("ok", self.i18n.tr("env_ready_log", java=info.get("java"), apktool=apk_v, signer=sig_v))

    # ------------------------------------------------------------------
    # Logging & Worker Lifecycle
    # ------------------------------------------------------------------
    def _log(self, level: str, text: str):
        colors = {
            "info": "#89B4FA",
            "cmd": "#F9E2AF",
            "out": "#CDD6F4",
            "ok": "#A6E3A1",
            "err": "#F38BA8",
        }
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(colors.get(level, "#CDD6F4")))
        cursor = self.console.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText(text + "\n", fmt)
        self.console.setTextCursor(cursor)
        self.console.ensureCursorVisible()

    def _set_busy(self, busy: bool):
        for btn in (self.btn_decompile, self.btn_build, self.btn_sign, self.btn_verify):
            btn.setEnabled(not busy)
        self.btn_cancel.setEnabled(busy)
        if busy:
            self.progress_bar.setRange(0, 0)
        else:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)

    def _start_steps(self, steps: list[CommandStep], on_success=None):
        t = self.i18n.tr
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, t("msg_busy_title"), t("msg_busy_body"))
            return
        missing = self.env.missing_components()
        if missing:
            QMessageBox.critical(self, t("msg_missing_title"), "\n".join(missing))
            return

        self._set_busy(True)
        self.worker = CommandWorker(self.env, self.i18n, steps, self)
        self.worker.log_line.connect(self._log)
        self.worker.step_started.connect(lambda msg: self.status_bar.showMessage(msg))

        def _done(ok: bool, summary: str):
            self._set_busy(False)
            self.status_bar.showMessage(summary)
            if ok:
                self._log("ok", f"=== {summary} ===")
                if on_success:
                    on_success()
            else:
                self._log("err", f"=== {summary} ===")
                QMessageBox.warning(self, t("msg_result_title"), summary)

        self.worker.finished_all.connect(_done)
        self.worker.start()

    def _cancel_worker(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self._log("err", self.i18n.tr("log_cancel_req"))

    # ------------------------------------------------------------------
    # Decompile Actions
    # ------------------------------------------------------------------
    def _set_decompile_apk(self, apk_path: Path):
        self.dec_apk_edit.setText(str(apk_path))
        suggested = self.env.workspace_dir / f"{apk_path.stem}_src"
        self.dec_out_edit.setText(str(suggested))

    def _browse_decompile_apk(self):
        path, _ = QFileDialog.getOpenFileName(
            self, self.i18n.tr("dlg_select_apk"), str(self.env.workspace_dir), "Android APK (*.apk);;All Files (*)"
        )
        if path:
            self._set_decompile_apk(Path(path))

    def _browse_decompile_out(self):
        path = QFileDialog.getExistingDirectory(self, self.i18n.tr("dlg_select_out"), str(self.env.workspace_dir))
        if path:
            self.dec_out_edit.setText(path)

    def _run_decompile(self):
        t = self.i18n.tr
        apk_str = self.dec_apk_edit.text().strip()
        out_str = self.dec_out_edit.text().strip()
        if not apk_str or not Path(apk_str).is_file():
            QMessageBox.warning(self, t("msg_no_apk_title"), t("msg_no_apk_dec"))
            return
        apk_path = Path(apk_str)
        out_dir = Path(out_str) if out_str else (self.env.workspace_dir / f"{apk_path.stem}_src")
        self.dec_out_edit.setText(str(out_dir))

        heap = self.heap_combo.currentText()
        cmd = [
            str(self.env.java_exe),
            f"-Xmx{heap}",
            "-jar",
            str(self.env.apktool_jar),
            "d",
            str(apk_path),
            "-o",
            str(out_dir),
        ]
        if self.mode_smali_rb.isChecked():
            cmd.append("--no-res")
        elif self.mode_res_rb.isChecked():
            cmd.append("--no-src")
        if self.chk_force.isChecked():
            cmd.append("-f")
        if self.chk_keep_broken.isChecked():
            cmd.append("--keep-broken-res")
        if self.chk_no_debug.isChecked():
            cmd.append("--no-debug-info")

        def _after_decompile():
            self._last_decompile_dir = out_dir
            self.smali_root_edit.setText(str(out_dir))
            self.build_src_edit.setText(str(out_dir))
            self.build_out_edit.setText(str(self.env.workspace_dir / f"{apk_path.stem}_rebuilt.apk"))
            self._load_smali_tree(str(out_dir))

        self._start_steps([CommandStep(t("step_decompile", name=apk_path.name), cmd)], on_success=_after_decompile)

    def _open_decompile_folder(self):
        target = Path(self.dec_out_edit.text().strip() or self.env.workspace_dir)
        if not target.exists():
            target = self.env.workspace_dir
        if os.name == "nt":
            os.startfile(str(target))
        else:
            subprocess.Popen(["xdg-open", str(target)])

    def _open_in_smali_browser(self):
        out_str = self.dec_out_edit.text().strip()
        if out_str and Path(out_str).is_dir():
            self.smali_root_edit.setText(out_str)
            self._load_smali_tree(out_str)
        self.tabs.setCurrentIndex(1)

    # ------------------------------------------------------------------
    # Smali Browser & Editor Actions
    # ------------------------------------------------------------------
    def _browse_smali_project(self):
        path = QFileDialog.getExistingDirectory(self, self.i18n.tr("dlg_select_proj"), str(self.env.workspace_dir))
        if path:
            self.smali_root_edit.setText(path)
            self._load_smali_tree(path)

    def _load_smali_tree(self, root_str: str):
        self.smali_tree.clear()
        self._last_file_count = 0
        if not root_str:
            self.smali_count_lbl.setText(self.i18n.tr("lbl_files_loaded", count=0))
            return
        root_path = Path(root_str)
        if not root_path.is_dir():
            return

        only_code = self.chk_only_smali.isChecked()
        allowed_ext = {".smali", ".xml", ".yml", ".yaml", ".json", ".txt"}
        dir_nodes: dict[Path, QTreeWidgetItem] = {}
        file_count = 0

        root_item = QTreeWidgetItem([root_path.name])
        root_item.setData(0, Qt.ItemDataRole.UserRole, str(root_path))
        self.smali_tree.addTopLevelItem(root_item)
        dir_nodes[root_path] = root_item

        for dirpath, dirnames, filenames in os.walk(root_path):
            dirnames.sort()
            filenames.sort()
            current_dir = Path(dirpath)
            parent_item = dir_nodes.get(current_dir)
            if parent_item is None:
                continue

            for d in dirnames:
                sub_path = current_dir / d
                item = QTreeWidgetItem([f"📁 {d}"])
                item.setData(0, Qt.ItemDataRole.UserRole, str(sub_path))
                parent_item.addChild(item)
                dir_nodes[sub_path] = item

            for f in filenames:
                fpath = current_dir / f
                if only_code and fpath.suffix.lower() not in allowed_ext:
                    continue
                item = QTreeWidgetItem([f])
                item.setData(0, Qt.ItemDataRole.UserRole, str(fpath))
                parent_item.addChild(item)
                file_count += 1

        root_item.setExpanded(True)
        self._last_file_count = file_count
        self.smali_count_lbl.setText(self.i18n.tr("lbl_files_loaded", count=file_count))
        if self.smali_filter_edit.text().strip():
            self._filter_smali_tree(self.smali_filter_edit.text())

    def _filter_smali_tree(self, query: str):
        q = query.strip().lower()

        def _visit(item: QTreeWidgetItem) -> bool:
            if item.childCount() == 0:
                visible = (not q) or (q in item.text(0).lower())
                item.setHidden(not visible)
                return visible
            any_visible = False
            for i in range(item.childCount()):
                if _visit(item.child(i)):
                    any_visible = True
            item.setHidden(not any_visible and bool(q))
            if q and any_visible:
                item.setExpanded(True)
            return any_visible

        for i in range(self.smali_tree.topLevelItemCount()):
            _visit(self.smali_tree.topLevelItem(i))

    def _on_tree_item_clicked(self, item: QTreeWidgetItem, _col: int):
        t = self.i18n.tr
        raw_path = item.data(0, Qt.ItemDataRole.UserRole)
        if not raw_path:
            return
        fpath = Path(raw_path)
        if not fpath.is_file():
            return
        if fpath.stat().st_size > 2 * 1024 * 1024:
            QMessageBox.information(self, t("msg_large_file_title"), t("msg_large_file_body"))
            return
        try:
            content = fpath.read_text(encoding="utf-8", errors="replace")
        except Exception as exc:
            QMessageBox.critical(self, t("msg_read_err"), str(exc))
            return

        self.current_edit_file = fpath
        self.editor_file_lbl.setText(str(fpath))
        self.highlighter.set_mode(fpath.suffix)
        self.code_editor.setPlainText(content)
        self.btn_save_smali.setEnabled(True)

    def _save_current_smali(self):
        t = self.i18n.tr
        if not self.current_edit_file or not self.btn_save_smali.isEnabled():
            return
        try:
            self.current_edit_file.write_text(self.code_editor.toPlainText(), encoding="utf-8")
            self.status_bar.showMessage(t("status_saved", name=self.current_edit_file.name), 4000)
            self._log("ok", t("log_saved", path=self.current_edit_file))
        except Exception as exc:
            QMessageBox.critical(self, t("msg_save_err"), str(exc))

    # ------------------------------------------------------------------
    # Build & Sign Actions
    # ------------------------------------------------------------------
    def _browse_build_src(self):
        path = QFileDialog.getExistingDirectory(self, self.i18n.tr("dlg_select_proj"), str(self.env.workspace_dir))
        if path:
            p = Path(path)
            self.build_src_edit.setText(str(p))
            self.build_out_edit.setText(str(self.env.workspace_dir / f"{p.name}_rebuilt.apk"))

    def _browse_build_out(self):
        path, _ = QFileDialog.getSaveFileName(
            self, self.i18n.tr("dlg_save_apk"), str(self.env.workspace_dir / "rebuilt.apk"), "Android APK (*.apk)"
        )
        if path:
            self.build_out_edit.setText(path)

    def _browse_sign_apk(self):
        path, _ = QFileDialog.getOpenFileName(
            self, self.i18n.tr("dlg_select_apk"), str(self.env.workspace_dir), "Android APK (*.apk);;All Files (*)"
        )
        if path:
            self.sign_apk_edit.setText(path)

    def _browse_keystore(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            self.i18n.tr("dlg_select_ks"),
            str(self.env.keystores_dir),
            "Keystore (*.jks *.keystore *.p12 *.bks);;All Files (*)",
        )
        if path:
            self.ks_path_edit.setText(path)

    def _toggle_custom_keystore_fields(self, checked: bool):
        self.ks_widget.setVisible(checked)

    def _open_new_keystore_dialog(self):
        dlg = KeystoreDialog(self.env, self.i18n, self)
        if dlg.exec() == KeystoreDialog.DialogCode.Accepted and dlg.created_path:
            self.sign_custom_rb.setChecked(True)
            self.ks_path_edit.setText(str(dlg.created_path))
            self.ks_alias_edit.setText(dlg.created_alias)
            self.ks_store_pass.setText(dlg.created_store_pass)
            self.ks_key_pass.setText(dlg.created_key_pass)

    def _build_sign_command(self, apk_path: Path) -> list[str] | None:
        t = self.i18n.tr
        cmd = [
            str(self.env.java_exe),
            "-jar",
            str(self.env.signer_jar),
            "-a",
            str(apk_path),
        ]
        if self.chk_sign_overwrite.isChecked():
            cmd.append("--overwrite")

        if self.sign_custom_rb.isChecked():
            ks_path = self.ks_path_edit.text().strip()
            alias = self.ks_alias_edit.text().strip()
            ks_pass = self.ks_store_pass.text()
            key_pass = self.ks_key_pass.text() or ks_pass
            if not ks_path or not Path(ks_path).is_file():
                QMessageBox.warning(self, t("msg_ks_missing_title"), t("msg_ks_missing_body"))
                return None
            if not alias or not ks_pass:
                QMessageBox.warning(self, t("msg_cred_missing_title"), t("msg_cred_missing_body"))
                return None
            cmd.extend(["--ks", ks_path, "--ksAlias", alias, "--ksPass", ks_pass, "--ksKeyPass", key_pass])

        return cmd

    def _run_build(self):
        t = self.i18n.tr
        src_str = self.build_src_edit.text().strip()
        out_str = self.build_out_edit.text().strip()
        if not src_str or not Path(src_str).is_dir():
            QMessageBox.warning(self, t("msg_no_proj_title"), t("msg_no_proj_body"))
            return
        src_dir = Path(src_str)
        out_apk = Path(out_str) if out_str else (self.env.workspace_dir / f"{src_dir.name}_rebuilt.apk")
        out_apk.parent.mkdir(parents=True, exist_ok=True)
        self.build_out_edit.setText(str(out_apk))

        heap = self.heap_combo.currentText()
        build_cmd = [
            str(self.env.java_exe),
            f"-Xmx{heap}",
            "-jar",
            str(self.env.apktool_jar),
            "b",
            str(src_dir),
            "-o",
            str(out_apk),
        ]
        steps = [CommandStep(t("step_build", name=src_dir.name), build_cmd)]

        if self.chk_auto_sign.isChecked():
            sign_cmd = self._build_sign_command(out_apk)
            if sign_cmd is None:
                return
            steps.append(CommandStep(t("step_sign", name=out_apk.name), sign_cmd))

        def _after_build():
            self.sign_apk_edit.setText(str(out_apk))

        self._start_steps(steps, on_success=_after_build)

    def _run_sign(self):
        t = self.i18n.tr
        apk_str = self.sign_apk_edit.text().strip()
        if not apk_str or not Path(apk_str).is_file():
            QMessageBox.warning(self, t("msg_no_apk_title"), t("msg_no_apk_sign"))
            return
        apk_path = Path(apk_str)
        cmd = self._build_sign_command(apk_path)
        if cmd is None:
            return
        self._start_steps([CommandStep(t("step_sign", name=apk_path.name), cmd)])

    def _run_verify(self):
        t = self.i18n.tr
        apk_str = self.sign_apk_edit.text().strip()
        if not apk_str or not Path(apk_str).is_file():
            QMessageBox.warning(self, t("msg_no_apk_title"), t("msg_no_apk_verify"))
            return
        apk_path = Path(apk_str)
        cmd = [
            str(self.env.java_exe),
            "-jar",
            str(self.env.signer_jar),
            "--verify",
            "-a",
            str(apk_path),
        ]
        self._start_steps([CommandStep(t("step_verify", name=apk_path.name), cmd)])


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("APK Forge Portable")
    app.setStyleSheet(DARK_STYLESHEET)
    window = ApkForgeWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
