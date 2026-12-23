from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QHBoxLayout, QLabel,
                             QLineEdit, QMainWindow, QPlainTextEdit, QProgressBar,
                             QPushButton, QVBoxLayout, QWidget)


class Events(QObject):
    state = pyqtSignal(str)
    answer = pyqtSignal(object)
    error = pyqtSignal(str)
    memory = pyqtSignal(str)
    level = pyqtSignal(int)
    utterance = pyqtSignal(object)
    done = pyqtSignal()
    ready = pyqtSignal()


class SecondaryWindow(QMainWindow):
    submitted = pyqtSignal(str)
    activated = pyqtSignal()
    cpu_changed = pyqtSignal(bool)
    closing = pyqtSignal()

    def __init__(self, settings, events):
        super().__init__()
        self.setWindowTitle("Stella · Trợ lý cá nhân")
        self.resize(1000, 650)
        self.setMinimumSize(760, 460)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        left, right = QVBoxLayout(), QVBoxLayout()
        layout.addLayout(left, 1)
        layout.addLayout(right, 3)
        title = QLabel("STELLA")
        title.setStyleSheet("font-size: 30px; font-weight: bold; color: #9ce5d5")
        left.addWidget(title)
        self.avatar = QLabel("A")
        self.avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.avatar.setFixedSize(190, 190)
        avatar_path = settings.data_dir / "voice_samples" / "avatar.png"
        if avatar_path.exists():
            self.avatar.setPixmap(QPixmap(str(avatar_path)).scaled(
                180, 180, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        left.addWidget(self.avatar)
        self.status = QLabel("Đang khởi tạo")
        left.addWidget(self.status)
        self.meter = QProgressBar()
        self.meter.setRange(0, 100)
        self.meter.setTextVisible(False)
        self.meter.setFixedHeight(14)
        left.addWidget(self.meter)
        self.listen = QPushButton("Nghe · Alt+Space")
        self.listen.setEnabled(False)
        self.listen.clicked.connect(self.activated.emit)
        left.addWidget(self.listen)
        self.force_cpu = QCheckBox("Ép chạy CPU")
        self.force_cpu.setChecked(settings.force_cpu)
        self.force_cpu.toggled.connect(self.cpu_changed.emit)
        left.addWidget(self.force_cpu)
        self.mode = QComboBox()
        for label, value in (("Tự động API / Web", "auto"), ("API", "api"), ("Web", "web")):
            self.mode.addItem(label, value)
        left.addWidget(self.mode)
        self.speak = QCheckBox("Đọc bằng giọng cá nhân")
        self.speak.setChecked((settings.data_dir / "voice_samples" / "ref_calm.wav").exists())
        left.addWidget(self.speak)
        left.addStretch()
        right.addWidget(QLabel("Không gian làm việc"))
        self.workspace = QPlainTextEdit()
        self.workspace.setReadOnly(True)
        self.workspace.setPlaceholderText("Câu trả lời và code sẽ hiện ở đây.")
        right.addWidget(self.workspace, 3)
        self.notices = QPlainTextEdit()
        self.notices.setReadOnly(True)
        self.notices.setMaximumHeight(130)
        self.notices.setPlaceholderText("Ký ức mới và thông báo")
        right.addWidget(self.notices, 1)
        row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Nhập câu hỏi…")
        self.send = QPushButton("Gửi")
        self.send.setEnabled(False)
        self.send.clicked.connect(self.submit)
        self.input.returnPressed.connect(self.submit)
        row.addWidget(self.input)
        row.addWidget(self.send)
        right.addLayout(row)
        self.setStyleSheet("""
            QWidget { background: #101b26; color: #e4edf5; font-size: 14px; }
            QPlainTextEdit, QLineEdit { background: #192938; border: 1px solid #30495c; padding: 10px; }
            QPushButton, QComboBox { background: #234859; padding: 10px; border-radius: 5px; }
            QPushButton:disabled { color: #72818b; background: #24313b; }
            QProgressBar::chunk { background: #7ee1c8; }
        """)
        events.state.connect(self.show_state)
        events.level.connect(self.meter.setValue)
        events.answer.connect(self.show_answer)
        events.memory.connect(lambda text: self.notices.appendPlainText("Đã nhớ: " + text))
        events.error.connect(lambda text: self.notices.appendPlainText("Lỗi: " + text))
        events.done.connect(lambda: self.set_busy(False))
        events.ready.connect(lambda: self.send.setEnabled(True))
        screens = QApplication.screens()
        if len(screens) > 1:
            self.move(screens[1].availableGeometry().topLeft())
        self.show_state("Đang khởi tạo")

    def submit(self):
        text = self.input.text().strip()
        if text and self.send.isEnabled():
            self.input.clear()
            self.submitted.emit(text)

    def set_busy(self, busy):
        self.send.setEnabled(not busy)
        self.mode.setEnabled(not busy)

    def show_state(self, state):
        self.status.setText(state)
        color = {"Ngủ": "#607586", "Đang nghe": "#7ee1c8", "Đang nghĩ": "#edca7c",
                 "Đang nói": "#bc9dff"}.get(state, "#607586")
        self.avatar.setStyleSheet(f"border: 3px solid {color}; border-radius: 20px; font-size: 90px;")

    def show_answer(self, reply):
        self.workspace.setPlainText(reply.display)
        self.notices.appendPlainText("Luồng: " + reply.route.upper())
        if reply.clipboard_error:
            self.notices.appendPlainText("Không chép được clipboard: " + reply.clipboard_error)

    def closeEvent(self, event):
        self.closing.emit()
        event.accept()
