import re
from PySide6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat


def _fmt(color: str, bold: bool = False, italic: bool = False) -> QTextCharFormat:
    fmt = QTextCharFormat()
    fmt.setForeground(QColor(color))
    if bold:
        fmt.setFontWeight(QFont.Weight.Bold)
    if italic:
        fmt.setFontItalic(True)
    return fmt


class SmaliXmlHighlighter(QSyntaxHighlighter):
    """Lightweight syntax highlighter for .smali and .xml files."""

    def __init__(self, document):
        super().__init__(document)
        self.mode = "smali"

        self.smali_rules: list[tuple[re.Pattern, QTextCharFormat]] = [
            # Directives (.class, .method, .end method, .locals, .field, etc.)
            (re.compile(r"\.[a-zA-Z0-9_-]+"), _fmt("#CBA6F7", bold=True)),
            # Access modifiers
            (
                re.compile(
                    r"\b(public|private|protected|static|final|synchronized|bridge|varargs|"
                    r"native|abstract|strictfp|synthetic|constructor|declared-synchronized|"
                    r"interface|enum|annotation|volatile|transient)\b"
                ),
                _fmt("#F38BA8"),
            ),
            # Dalvik opcodes
            (
                re.compile(
                    r"\b(invoke-[a-z0-9/-]+|const[a-z0-9/-]*|move[a-z0-9/-]*|return[a-z0-9/-]*|"
                    r"if-[a-z0-9]+|goto[a-z0-9/-]*|iget[a-z0-9/-]*|iput[a-z0-9/-]*|"
                    r"sget[a-z0-9/-]*|sput[a-z0-9/-]*|aget[a-z0-9/-]*|aput[a-z0-9/-]*|"
                    r"new-instance|new-array|check-cast|instance-of|throw|nop|packed-switch|sparse-switch)\b"
                ),
                _fmt("#89B4FA", bold=True),
            ),
            # Registers (v0, p0, etc.)
            (re.compile(r"\b[vp]\d+\b"), _fmt("#FAB387")),
            # Type descriptors (Ljava/lang/String;)
            (re.compile(r"L[a-zA-Z0-9_/$]+;"), _fmt("#94E2D5")),
            # Labels (:cond_0, :goto_1)
            (re.compile(r":[a-zA-Z0-9_]+"), _fmt("#F9E2AF")),
            # Hex & numeric literals
            (re.compile(r"\b-?0x[0-9a-fA-F]+\b"), _fmt("#FAB387")),
            # Strings
            (re.compile(r'"(?:\\.|[^"\\])*"'), _fmt("#A6E3A1")),
            # Comments (# ...)
            (re.compile(r"#.*$"), _fmt("#6C7086", italic=True)),
        ]

        self.xml_rules: list[tuple[re.Pattern, QTextCharFormat]] = [
            (re.compile(r"</?[a-zA-Z0-9_:-]+|/?>"), _fmt("#89B4FA", bold=True)),
            (re.compile(r"\b[a-zA-Z0-9_:-]+(?=\s*=)"), _fmt("#F9E2AF")),
            (re.compile(r'"[^"]*"'), _fmt("#A6E3A1")),
            (re.compile(r"<!--.*?-->"), _fmt("#6C7086", italic=True)),
        ]

    def set_mode(self, ext: str):
        ext = ext.lower()
        self.mode = "xml" if ext in (".xml", ".yml", ".yaml") else "smali"
        self.rehighlight()

    def highlightBlock(self, text: str):
        rules = self.xml_rules if self.mode == "xml" else self.smali_rules
        for pattern, fmt in rules:
            for match in pattern.finditer(text):
                start, end = match.span()
                self.setFormat(start, end - start, fmt)
