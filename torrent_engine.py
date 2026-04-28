import subprocess
import aria2p
import os
import time
import sys
import psutil

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class TorrentManager:
    def __init__(self):
        self.clean_old_processes()
        
        aria_exe = resource_path("aria2c.exe")
        CREATE_NO_WINDOW = 0x08000000 
        
        self.save_path = os.path.join(os.path.expanduser("~"), "Downloads", "PVMatorrent")
        if not os.path.exists(self.save_path):
            os.makedirs(self.save_path)

        try:
            self.process = subprocess.Popen(
                [
                    aria_exe, 
                    "--enable-rpc", 
                    "--rpc-listen-all=true", 
                    "--quiet=true",
                    "--bt-require-crypto=true",
                    "--bt-min-crypto-level=arc4",
                    "--listen-port=50000-50100",
                    "--dht-listen-port=50000-50100",
                    "--bt-enable-lpd=false",
                    "--peer-id-prefix=-DE13F0-",
                    "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/110.0.0.0 Safari/537.36"
                ],
                creationflags=CREATE_NO_WINDOW,
                shell=False
            )
        except Exception:
            pass

        time.sleep(1.5)
        self.api = aria2p.API(aria2p.Client(host="http://localhost", port=6800))

    def clean_old_processes(self):
        for proc in psutil.process_iter(['name']):
            try:
                if proc.info['name'] and "aria2c" in proc.info['name'].lower():
                    proc.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

    def terminate(self):
        try:
            self.process.terminate()
            self.clean_old_processes()
        except:
            pass

    def set_save_path(self, new_path):
        if os.path.exists(new_path):
            self.save_path = os.path.abspath(new_path)
            return True
        return False

    def add_magnet(self, magnet_link):
        try:
            self.api.add_magnet(magnet_link, options={
                "dir": self.save_path,
                "bt-remove-unselected-file": "true"
            })
        except: pass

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
                    "name": d.name if d.name else "Loading metadata...",
                    "progress": f"{d.progress:.2f}%",
                    "speed": d.download_speed_string(),
                    "size": d.total_length_string(),
                    "state": d.status,
                    "dir": d.dir
                })
        except: pass
        return status_list