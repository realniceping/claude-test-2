"""
Main GUI Application for File Manager
"""
import sys
from pathlib import Path
from typing import Optional

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTableWidget, QTableWidgetItem, QLineEdit,
    QComboBox, QLabel, QSplitter, QTextEdit, QMessageBox,
    QDialog, QSpinBox, QFileDialog, QProgressBar, QTabWidget
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon, QColor, QFont

from config import (
    APP_NAME, APP_VERSION, WINDOW_WIDTH, WINDOW_HEIGHT,
    WINDOW_TITLE, SORT_OPTIONS, ANTHROPIC_API_KEY
)
from file_manager import FileManager, FileItem
from ai_analyzer import DocumentAnalyzer


class AnalysisWorker(QThread):
    """Worker thread for document analysis"""
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, analyzer: DocumentAnalyzer, file_path: Path, query: str = ""):
        super().__init__()
        self.analyzer = analyzer
        self.file_path = file_path
        self.query = query

    def run(self):
        try:
            result = self.analyzer.analyze_document(self.file_path, self.query)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class SettingsDialog(QDialog):
    """Settings dialog for application configuration"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Настройки")
        self.setGeometry(100, 100, 400, 200)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()

        # API Key setting
        api_layout = QHBoxLayout()
        api_layout.addWidget(QLabel("API Key Claude:"))
        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_input.setText(ANTHROPIC_API_KEY or "")
        api_layout.addWidget(self.api_key_input)
        layout.addLayout(api_layout)

        # Buttons
        button_layout = QHBoxLayout()
        save_btn = QPushButton("Сохранить")
        save_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        layout.addLayout(button_layout)

        self.setLayout(layout)

    def get_api_key(self) -> str:
        return self.api_key_input.text()


class FileManagerApp(QMainWindow):
    """Main application window"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(WINDOW_TITLE)
        self.setGeometry(100, 100, WINDOW_WIDTH, WINDOW_HEIGHT)

        self.file_manager = FileManager()
        self.analyzer: Optional[DocumentAnalyzer] = None
        self.analysis_worker: Optional[AnalysisWorker] = None
        self.current_file: Optional[FileItem] = None

        # Try to initialize analyzer
        self._init_analyzer()

        self.setup_ui()
        self.load_home_directory()

    def _init_analyzer(self):
        """Initialize the AI analyzer"""
        try:
            if ANTHROPIC_API_KEY:
                self.analyzer = DocumentAnalyzer()
            else:
                print("Warning: ANTHROPIC_API_KEY not configured. Document analysis disabled.")
        except Exception as e:
            print(f"Warning: Could not initialize analyzer: {e}")

    def setup_ui(self):
        """Setup user interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)

        # Top toolbar
        toolbar_layout = self._create_toolbar()
        main_layout.addLayout(toolbar_layout)

        # Main content area with splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left side: File browser
        left_widget = self._create_file_browser()
        splitter.addWidget(left_widget)

        # Right side: Tabs for info and analysis
        right_widget = self._create_right_panel()
        splitter.addWidget(right_widget)

        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)

        main_layout.addWidget(splitter)

        # Status bar
        self.statusBar().showMessage("Готово")

    def _create_toolbar(self) -> QHBoxLayout:
        """Create toolbar with controls"""
        layout = QHBoxLayout()

        # Path input
        layout.addWidget(QLabel("Путь:"))
        self.path_input = QLineEdit()
        self.path_input.setText(str(self.file_manager.current_path))
        self.path_input.returnPressed.connect(self.navigate_to_path)
        layout.addWidget(self.path_input)

        # Browse button
        browse_btn = QPushButton("Обзор...")
        browse_btn.clicked.connect(self.browse_directory)
        layout.addWidget(browse_btn)

        # Separator
        layout.addSpacing(20)

        # Sort controls
        layout.addWidget(QLabel("Сортировка:"))
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(SORT_OPTIONS)
        self.sort_combo.currentTextChanged.connect(self.on_sort_changed)
        layout.addWidget(self.sort_combo)

        # Reverse sort checkbox (using button as toggle)
        self.reverse_btn = QPushButton("↓↑")
        self.reverse_btn.setMaximumWidth(50)
        self.reverse_btn.setCheckable(True)
        self.reverse_btn.clicked.connect(self.on_reverse_sort)
        layout.addWidget(self.reverse_btn)

        # Refresh button
        refresh_btn = QPushButton("Обновить")
        refresh_btn.clicked.connect(self.reload_directory)
        layout.addWidget(refresh_btn)

        # Settings button
        settings_btn = QPushButton("⚙️ Настройки")
        settings_btn.clicked.connect(self.show_settings)
        layout.addWidget(settings_btn)

        return layout

    def _create_file_browser(self) -> QWidget:
        """Create file browser widget"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # File table
        self.file_table = QTableWidget()
        self.file_table.setColumnCount(5)
        self.file_table.setHorizontalHeaderLabels(["Название", "Тип", "Размер", "Дата", "Версия"])
        self.file_table.itemSelectionChanged.connect(self.on_file_selected)
        self.file_table.itemDoubleClicked.connect(self.on_file_double_clicked)
        layout.addWidget(self.file_table)

        return widget

    def _create_right_panel(self) -> QWidget:
        """Create right panel with tabs"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Tab widget
        tabs = QTabWidget()

        # Info tab
        info_tab = self._create_info_tab()
        tabs.addTab(info_tab, "Информация")

        # Analysis tab
        analysis_tab = self._create_analysis_tab()
        tabs.addTab(analysis_tab, "Анализ AI")

        layout.addWidget(tabs)
        return widget

    def _create_info_tab(self) -> QWidget:
        """Create file info tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # File info display
        self.info_text = QTextEdit()
        self.info_text.setReadOnly(True)
        layout.addWidget(self.info_text)

        return widget

    def _create_analysis_tab(self) -> QWidget:
        """Create AI analysis tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # Analysis button
        self.analyze_btn = QPushButton("Анализировать документ")
        self.analyze_btn.clicked.connect(self.analyze_document)
        self.analyze_btn.setEnabled(False)
        layout.addWidget(self.analyze_btn)

        # Analysis result display
        self.analysis_text = QTextEdit()
        self.analysis_text.setReadOnly(True)
        layout.addWidget(self.analysis_text)

        # Follow-up question area
        layout.addWidget(QLabel("Задать вопрос по документу:"))
        self.question_input = QLineEdit()
        self.question_input.setPlaceholderText("Введите вопрос...")
        self.question_input.returnPressed.connect(self.ask_followup)
        layout.addWidget(self.question_input)

        # Ask button
        ask_btn = QPushButton("Задать вопрос")
        ask_btn.clicked.connect(self.ask_followup)
        ask_btn.setEnabled(False)
        self.ask_btn = ask_btn
        layout.addWidget(ask_btn)

        return widget

    def load_home_directory(self):
        """Load home directory on startup"""
        self.file_manager.set_path(Path.home())
        self.reload_directory()

    def navigate_to_path(self):
        """Navigate to path entered in input"""
        path = self.path_input.text()
        if self.file_manager.set_path(path):
            self.reload_directory()
        else:
            QMessageBox.warning(self, "Ошибка", f"Не удалось открыть путь: {path}")

    def browse_directory(self):
        """Open directory browser dialog"""
        path = QFileDialog.getExistingDirectory(self, "Выберите папку")
        if path:
            self.path_input.setText(path)
            self.navigate_to_path()

    def reload_directory(self):
        """Reload current directory"""
        self.statusBar().showMessage("Загрузка...")
        self.file_manager.scan_directory()
        self.update_file_table()
        self.statusBar().showMessage(f"Файлов: {len(self.file_manager.files)}")

    def on_sort_changed(self, sort_option: str):
        """Handle sort option change"""
        reverse = self.reverse_btn.isChecked()
        self.file_manager.set_sort(sort_option, reverse)
        self.update_file_table()

    def on_reverse_sort(self):
        """Toggle reverse sort"""
        reverse = self.reverse_btn.isChecked()
        self.file_manager.set_sort(self.sort_combo.currentText(), reverse)
        self.update_file_table()

    def update_file_table(self):
        """Update file table display"""
        files = self.file_manager.get_filtered_files()
        self.file_table.setRowCount(len(files))

        for row, file_item in enumerate(files):
            self.file_table.setItem(row, 0, QTableWidgetItem(file_item.name))
            self.file_table.setItem(row, 1, QTableWidgetItem(file_item.file_type))
            self.file_table.setItem(row, 2, QTableWidgetItem(file_item.size_str))
            self.file_table.setItem(row, 3, QTableWidgetItem(file_item.modified_date_str))
            self.file_table.setItem(row, 4, QTableWidgetItem(file_item.version))

        # Auto-resize columns
        self.file_table.resizeColumnsToContents()

    def on_file_selected(self):
        """Handle file selection"""
        selected_rows = self.file_table.selectedIndexes()
        if not selected_rows:
            return

        row = selected_rows[0].row()
        files = self.file_manager.get_filtered_files()
        if row < len(files):
            self.current_file = files[row]
            self.update_info_panel()

            # Update analysis button state
            if self.current_file and not self.current_file.is_dir:
                can_analyze = self.current_file.extension.lower() in [".pdf", ".jpg", ".jpeg", ".png", ".tiff", ".tif"]
                self.analyze_btn.setEnabled(can_analyze and self.analyzer is not None)
            else:
                self.analyze_btn.setEnabled(False)

    def on_file_double_clicked(self):
        """Handle file double-click"""
        if self.current_file and self.current_file.is_dir:
            self.file_manager.set_path(self.current_file.path)
            self.path_input.setText(str(self.current_file.path))
            self.reload_directory()

    def update_info_panel(self):
        """Update information panel"""
        if not self.current_file:
            self.info_text.setText("")
            return

        info = self.file_manager.get_file_info(self.current_file)
        text = f"""
        <b>Название:</b> {info['name']}<br>
        <b>Тип:</b> {info['type']}<br>
        <b>Размер:</b> {info['size']}<br>
        <b>Дата изменения:</b> {info['modified']}<br>
        <b>Версия:</b> {info['version']}<br>
        <b>Путь:</b> {info['path']}<br>
        """
        self.info_text.setHtml(text)

    def analyze_document(self):
        """Analyze selected document"""
        if not self.current_file or not self.analyzer:
            QMessageBox.warning(self, "Ошибка", "Выберите документ для анализа")
            return

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.analyze_btn.setEnabled(False)
        self.analysis_text.setText("Анализирую документ...")

        self.analysis_worker = AnalysisWorker(self.analyzer, self.current_file.path)
        self.analysis_worker.finished.connect(self.on_analysis_finished)
        self.analysis_worker.error.connect(self.on_analysis_error)
        self.analysis_worker.start()

    def on_analysis_finished(self, result: dict):
        """Handle analysis completion"""
        self.progress_bar.setVisible(False)
        self.analyze_btn.setEnabled(True)

        if result.get("success"):
            text = f"<b>{result.get('file_name')}</b><br><br>{result.get('analysis', '')}"
            self.analysis_text.setHtml(text)
            self.ask_btn.setEnabled(True)
        else:
            error = result.get("error", "Unknown error")
            self.analysis_text.setHtml(f"<span style='color: red;'>Ошибка: {error}</span>")
            self.ask_btn.setEnabled(False)

    def on_analysis_error(self, error: str):
        """Handle analysis error"""
        self.progress_bar.setVisible(False)
        self.analyze_btn.setEnabled(True)
        self.analysis_text.setHtml(f"<span style='color: red;'>Ошибка: {error}</span>")
        self.ask_btn.setEnabled(False)

    def ask_followup(self):
        """Ask follow-up question"""
        question = self.question_input.text()
        if not question or not self.analyzer:
            return

        self.question_input.setEnabled(False)
        self.ask_btn.setEnabled(False)

        result = self.analyzer.ask_followup(question)

        if result.get("success"):
            response = result.get("response", "")
            current_text = self.analysis_text.toHtml()
            self.analysis_text.setHtml(f"{current_text}<hr><b>Вопрос:</b> {question}<br><b>Ответ:</b> {response}")
            self.question_input.clear()
        else:
            QMessageBox.warning(self, "Ошибка", result.get("error", "Unknown error"))

        self.question_input.setEnabled(True)
        self.ask_btn.setEnabled(True)

    def show_settings(self):
        """Show settings dialog"""
        dialog = SettingsDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            api_key = dialog.get_api_key()
            if api_key:
                try:
                    self.analyzer = DocumentAnalyzer(api_key)
                    QMessageBox.information(self, "Успех", "Настройки сохранены")
                except Exception as e:
                    QMessageBox.warning(self, "Ошибка", f"Не удалось инициализировать анализатор: {e}")


def main():
    """Main entry point"""
    app = QApplication(sys.argv)

    # Set application style
    app.setStyle('Fusion')

    window = FileManagerApp()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
