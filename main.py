import sys, os, json
from PyQt6.QtWidgets import (QApplication, QMainWindow, QTabWidget, QWidget, 
                             QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, 
                             QTableWidget, QTableWidgetItem, QHeaderView, 
                             QFileDialog, QMenu, QDialog, QFormLayout, QMessageBox, QLabel)
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QAction, QIcon, QFont
from torrent_engine import TorrentManager
from search_engine import SearchEngine

class AddSourceDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nueva Fuente Inteligente")
        self.setMinimumWidth(450)
        layout = QFormLayout(self)

        self.site_name = QLineEdit()
        self.search_url = QLineEdit()
        self.search_url.setPlaceholderText("https://web.com/search?q={query}")

        help_text = QLabel("<b>Cómo añadir una web:</b><br>"
                           "1. Busca algo en la web de torrents.<br>"
                           "2. Copia la URL y pégala aquí.<br>"
                           "3. Sustituye lo que buscaste por <b>{query}</b>")
        help_text.setWordWrap(True)
        help_text.setStyleSheet("background-color: #f9f9f9; padding: 5px; border-radius: 3px;")

        layout.addRow(help_text)
        layout.addRow("Nombre del Sitio:", self.site_name)
        layout.addRow("URL de Búsqueda:", self.search_url)

        self.btn = QPushButton("Verificar y Guardar")
        self.btn.setFixedHeight(35)
        self.btn.clicked.connect(self.accept)
        layout.addRow(self.btn)

    def get_data(self):
        return {"site_name": self.site_name.text(), "search_url": self.search_url.text()}

class PvmaTorrent(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PvmaTorrent")
        self.resize(1100, 700)
        
        self.engine = TorrentManager()
        self.searcher = SearchEngine()
        self.current_downloads = []

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.init_search_tab()
        self.init_downloads_tab()

        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_downloads)
        self.timer.start(1500)

    def init_search_tab(self):
        layout = QVBoxLayout()
        
        # Barra superior
        top_bar = QHBoxLayout()
        self.path_edit = QLineEdit(self.engine.save_path)
        self.path_edit.setReadOnly(True)
        btn_path = QPushButton("Carpeta")
        btn_path.clicked.connect(self.change_folder)
        btn_add = QPushButton("Nueva Web")
        btn_add.clicked.connect(self.add_source)
        top_bar.addWidget(self.path_edit)
        top_bar.addWidget(btn_path)
        top_bar.addWidget(btn_add)

        # Buscador
        search_box = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Nombre de la peli, juego o serie...")
        self.search_input.setFixedHeight(30)
        self.search_input.returnPressed.connect(self.run_search)
        btn_search = QPushButton("Buscar")
        btn_search.clicked.connect(self.run_search)
        search_box.addWidget(self.search_input)
        search_box.addWidget(btn_search)

        self.search_table = QTableWidget(0, 4)
        self.search_table.setHorizontalHeaderLabels(["Resultado", "Peso", "Seeds", "Acción"])
        self.search_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.search_table.setAlternatingRowColors(True)

        layout.addLayout(top_bar)
        layout.addLayout(search_box)
        layout.addWidget(self.search_table)

        container = QWidget()
        container.setLayout(layout)
        self.tabs.addTab(container, "Buscador")

    def add_source(self):
        diag = AddSourceDialog(self)
        if diag.exec():
            data = diag.get_data()
            if "{query}" not in data['search_url']:
                QMessageBox.critical(self, "Error", "La URL debe contener {query}")
                return
            
            fname = f"sources/{data['site_name'].lower().replace(' ', '_')}.json"
            with open(fname, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4)
            QMessageBox.information(self, "Listo", f"Fuente '{data['site_name']}' activada.")

    def run_search(self):
        q = self.search_input.text()
        if not q: return
        self.search_table.setRowCount(0)
        results = self.searcher.search_all(q)
        for res in results:
            row = self.search_table.rowCount()
            self.search_table.insertRow(row)
            self.search_table.setItem(row, 0, QTableWidgetItem(res['name']))
            self.search_table.setItem(row, 1, QTableWidgetItem(res['size']))
            self.search_table.setItem(row, 2, QTableWidgetItem(res['seeds']))
            btn = QPushButton("Descargar")
            btn.clicked.connect(lambda _, m=res['magnet']: self.start_dl(m))
            self.search_table.setCellWidget(row, 3, btn)

    def change_folder(self):
        f = QFileDialog.getExistingDirectory(self, "Seleccionar Carpeta")
        if f:
            self.engine.set_save_path(f)
            self.path_edit.setText(f)

    def start_dl(self, magnet):
        self.engine.add_magnet(magnet)
        self.tabs.setCurrentIndex(1)

    def init_downloads_tab(self):
        layout = QVBoxLayout()
        self.dl_table = QTableWidget(0, 5)
        self.dl_table.setHorizontalHeaderLabels(["Nombre", "Tamaño", "Progreso", "Velocidad", "Estado"])
        self.dl_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.dl_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.dl_table.customContextMenuRequested.connect(self.show_context_menu)
        layout.addWidget(self.dl_table)
        container = QWidget()
        container.setLayout(layout)
        self.tabs.addTab(container, "Descargas")

    def show_context_menu(self, pos):
        item = self.dl_table.itemAt(pos)
        if not item: return
        data = self.current_downloads[item.row()]
        menu = QMenu()
        p_text = "Reanudar" if data['state'] == 'paused' else "Pausar"
        act_p = QAction(p_text, self)
        act_p.triggered.connect(lambda: self.engine.resume_torrent(data['gid']) if data['state'] == 'paused' else self.engine.pause_torrent(data['gid']))
        
        act_f = QAction("📂 Abrir Carpeta", self)
        act_f.triggered.connect(lambda: os.startfile(data['dir']))
        
        act_d = QAction("❌ Eliminar", self)
        act_d.triggered.connect(lambda: self.engine.remove_torrent(data['gid']))
        
        menu.addActions([act_p, act_f, act_d])
        menu.exec(self.dl_table.mapToGlobal(pos))

    def refresh_downloads(self):
        self.current_downloads = self.engine.get_status()
        self.dl_table.setRowCount(len(self.current_downloads))
        for i, d in enumerate(self.current_downloads):
            self.dl_table.setItem(i, 0, QTableWidgetItem(d['name']))
            self.dl_table.setItem(i, 1, QTableWidgetItem(d['size']))
            self.dl_table.setItem(i, 2, QTableWidgetItem(d['progress']))
            self.dl_table.setItem(i, 3, QTableWidgetItem(d['speed']))
            self.dl_table.setItem(i, 4, QTableWidgetItem(d['state']))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PvmaTorrent()
    window.show()
    sys.exit(app.exec())