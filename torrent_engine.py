import subprocess
import aria2p
import os
import time
import sys

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class TorrentManager:
    def __init__(self):
        aria_exe = resource_path("aria2c.exe")
        CREATE_NO_WINDOW = 0x08000000 
        
        # Ruta persistente en Descargas
        self.save_path = os.path.join(os.path.expanduser("~"), "Downloads", "PVMatorrent")
        if not os.path.exists(self.save_path):
            os.makedirs(self.save_path)

        try:
            # Añadimos parámetros para optimizar la conexión y evitar bloqueos
            self.process = subprocess.Popen(
                [aria_exe, "--enable-rpc", "--rpc-listen-all=true", 
                 "--rpc-allow-origin-all=true", "--quiet=true", "--max-connection-per-server=16"],
                creationflags=CREATE_NO_WINDOW,
                shell=False
            )
        except FileNotFoundError:
            print("ERROR: aria2c.exe no encontrado.")

        time.sleep(1.5)
        self.api = aria2p.API(aria2p.Client(host="http://localhost", port=6800))

    def set_save_path(self, new_path):
        if os.path.exists(new_path):
            self.save_path = os.path.abspath(new_path)
            return True
        return False

    def add_magnet(self, magnet_link):
        try:
            self.api.add_magnet(magnet_link, options={"dir": self.save_path})
        except Exception as e:
            print(f"Error al añadir magnet: {e}")

    def pause_torrent(self, gid):
        try: self.api.get_download(gid).pause()
        except: pass

    def resume_torrent(self, gid):
        try: self.api.get_download(gid).resume()
        except: pass

    def remove_torrent(self, gid, files=False):
        try:
            download = self.api.get_download(gid)
            download.remove(force=True, files=files)
        except: pass

    def get_status(self):
        status_list = []
        try:
            for d in self.api.get_downloads():
                status_list.append({
                    "gid": d.gid,
                    "name": d.name if d.name else "Recuperando metadatos...",
                    "progress": f"{d.progress:.2f}%",
                    "speed": d.download_speed_string(),
                    "size": d.total_length_string(),
                    "state": d.status,
                    "dir": d.dir
                })
        except: pass
        return status_list