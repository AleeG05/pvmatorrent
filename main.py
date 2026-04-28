import sys, os, json
from PyQt6.QtWidgets import (QApplication, QMainWindow, QTabWidget, QWidget, 
                             QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, 
                             QTableWidget, QTableWidgetItem, QHeaderView, 
                             QFileDialog, QMenu, QDialog, QFormLayout, QMessageBox, QLabel)
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QAction
from torrent_engine import TorrentManager
from search_engine import SearchEngine

class AddSourceDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Torrent Source")
        layout = QFormLayout(self)
        self.site_name = QLineEdit()
        self.search_url = QLineEdit()
        self.search_url.setPlaceholderText("https://site.com/search?q={query}")
        
        help_t = QLabel("Go to the website, search for anything, copy the URL and replace your search term with {query}")
        help_t.setWordWrap(True)

        layout.addRow(help_t)
        layout.addRow("Site Name:", self.site_name)
        layout.addRow("Search URL:", self.search_url)
        self.btn = QPushButton("Save Source")
        self.btn.clicked.connect(self.accept)
        layout.addRow(self.btn)

    def get_data(self):
        return {"site_name": self.site_name.text(), "search_url": self.search_url.text()}

class PvmaTorrent(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PVMatorrent Pro")
        self.resize(1100, 700)
        self.engine = TorrentManager()
        self.searcher = SearchEngine()
        self.current_downloads = []

        tabs = QTabWidget()
        self.setCentralWidget(tabs)

        search_widget = QWidget()
        search_ly = QVBoxLayout(search_widget)
        top = QHBoxLayout()
        self.p_display = QLineEdit(self.engine.save_path)
        self.p_display.setReadOnly(True)
        btn_path = QPushButton("Download Folder")
        btn_path.clicked.connect(self.change_folder)
        btn_add = QPushButton("Add Web Source")
        btn_add.clicked.connect(self.add_source)
        top.addWidget(self.p_display); top.addWidget(btn_path); top.addWidget(btn_add)
        
        bar = QHBoxLayout()
        self.s_input = QLineEdit(); self.s_input.setPlaceholderText("Search here...")
        self.s_input.returnPressed.connect(self.run_search)
        btn_go = QPushButton("Search"); btn_go.clicked.connect(self.run_search)
        bar.addWidget(self.s_input); bar.addWidget(btn_go)

        self.s_table = QTableWidget(0, 4)
        self.s_table.setHorizontalHeaderLabels(["Name", "Size", "Status", "Action"])
        self.s_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        
        search_ly.addLayout(top); search_ly.addLayout(bar); search_ly.addWidget(self.s_table)
        tabs.addTab(search_widget, "Search")

        self.dl_table = QTableWidget(0, 5)
        self.dl_table.setHorizontalHeaderLabels(["Name", "Total Size", "Progress", "Speed", "State"])
        self.dl_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.dl_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.dl_table.customContextMenuRequested.connect(self.show_context)
        tabs.addTab(self.dl_table, "Downloads")

        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1500)

    def closeEvent(self, event):
        self.engine.terminate()
        event.accept()

    def add_source(self):
        d = AddSourceDialog(self)
        if d.exec():
            data = d.get_data()
            if data['site_name']:
                with open(f"sources/{data['site_name'].lower().replace(' ', '_')}.json", 'w') as f:
                    json.dump(data, f)

    def run_search(self):
        query = self.s_input.text()
        if not query: return
        self.s_table.setRowCount(0)
        for r in self.searcher.search_all(query):
            row = self.s_table.rowCount()
            self.s_table.insertRow(row)
            self.s_table.setItem(row, 0, QTableWidgetItem(r['name']))
            self.s_table.setItem(row, 1, QTableWidgetItem(r['size']))
            self.s_table.setItem(row, 2, QTableWidgetItem(r['seeds']))
            b = QPushButton("Download"); b.clicked.connect(lambda _, m=r['magnet']: self.engine.add_magnet(m))
            self.s_table.setCellWidget(row, 3, b)

    def change_folder(self):
        f = QFileDialog.getExistingDirectory(self, "Select Folder")
        if f: self.engine.set_save_path(f); self.p_display.setText(f)

    def show_context(self, pos):
        item = self.dl_table.itemAt(pos)
        if not item: return
        data = self.current_downloads[item.row()]
        menu = QMenu()
        p_text = "Resume" if data['state'] == 'paused' else "Pause"
        a_p = QAction(p_text, self)
        a_p.triggered.connect(lambda: self.engine.resume_torrent(data['gid']) if data['state'] == 'paused' else self.engine.pause_torrent(data['gid']))
        a_f = QAction("Open Folder", self)
        a_f.triggered.connect(lambda: os.startfile(data['dir']))
        a_d = QAction("Delete", self)
        a_d.triggered.connect(lambda: self.engine.remove_torrent(data['gid']))
        menu.addActions([a_p, a_f, a_d]); menu.exec(self.dl_table.mapToGlobal(pos))

    def refresh(self):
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
    w = PvmaTorrent(); w.show()
    sys.exit(app.exec())