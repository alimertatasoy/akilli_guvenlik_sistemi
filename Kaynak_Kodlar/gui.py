import os
import sys

# Fix TCL/TK library path for Laragon Python environment
os.environ["TCL_LIBRARY"] = r"C:\laragon\bin\python\python-3.13\tcl\tcl8.6"
os.environ["TK_LIBRARY"] = r"C:\laragon\bin\python\python-3.13\tcl\tk8.6"

import subprocess
import psutil
import customtkinter as ctk
from tkinter import messagebox

# Set up CustomTkinter appearance
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

ENV_PATH = ".env"
STARTUP_LNK_PATH = os.path.join(
    os.getenv("APPDATA", ""),
    r"Microsoft\Windows\Start Menu\Programs\Startup\GuvenlikKamerasi.lnk"
)
LAUNCH_VBS_PATH = os.path.abspath("launch.vbs")
WORKING_DIR = os.path.abspath(".")

def read_env():
    config_data = {}
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    config_data[key.strip()] = val.strip()
    return config_data

def save_env(config_data):
    # Read existing lines to preserve comments
    lines = []
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            lines = f.readlines()
    
    updated_keys = set()
    new_lines = []
    
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key, _ = stripped.split("=", 1)
            key = key.strip()
            if key in config_data:
                new_lines.append(f"{key}={config_data[key]}\n")
                updated_keys.add(key)
                continue
        new_lines.append(line)
        
    # Append any keys that weren't in the original file
    for key, val in config_data.items():
        if key not in updated_keys:
            new_lines.append(f"{key}={val}\n")
            
    with open(ENV_PATH, "w", encoding="utf-8") as f:
        f.writelines(new_lines)

class CameraGUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Akıllı Güvenlik Sistemi - Kontrol Paneli")
        self.geometry("600x710")
        self.resizable(False, False)
        
        # Load configuration
        self.config_data = read_env()
        
        # Main Title Label
        self.title_label = ctk.CTkLabel(
            self, text="Akıllı Güvenlik Sistemi Ayarları", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.title_label.pack(pady=20)
        
        # Form Container
        self.form_frame = ctk.CTkFrame(self)
        self.form_frame.pack(fill="both", expand=True, padx=30, pady=10)
        
        # Inputs definitions
        self.entries = {}
        self.create_input("Telegram Bot Token:", "TELEGRAM_BOT_TOKEN")
        self.create_input("Telegram Chat ID:", "TELEGRAM_CHAT_ID")
        self.create_input("Kamera İndeksi (Varsayılan 0):", "CAMERA_INDEX")
        self.create_input("Uyarı Bekleme Süresi (Saniye):", "DETECTION_COOLDOWN_SECONDS")
        self.create_input("İşleme FPS Değeri (Örn. 1.0):", "PROCESS_FPS")
        self.create_input("Hareket Eşiği (Varsayılan 1000):", "MOTION_THRESHOLD")
        
        # Active Hours (Horizontal layout)
        self.hours_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        self.hours_frame.pack(fill="x", padx=15, pady=8)
        
        lbl_hours = ctk.CTkLabel(self.hours_frame, text="Aktif Çalışma Saatleri (Başlangıç - Bitiş):", width=250, anchor="w")
        lbl_hours.pack(side="left")
        
        self.entry_start = ctk.CTkEntry(self.hours_frame, width=60)
        self.entry_start.insert(0, self.config_data.get("ACTIVE_HOURS_START", "0"))
        self.entry_start.pack(side="left", padx=5)
        
        lbl_dash = ctk.CTkLabel(self.hours_frame, text="-")
        lbl_dash.pack(side="left")
        
        self.entry_end = ctk.CTkEntry(self.hours_frame, width=60)
        self.entry_end.insert(0, self.config_data.get("ACTIVE_HOURS_END", "24"))
        self.entry_end.pack(side="left", padx=5)
        
        # Autostart switch
        self.autostart_var = ctk.BooleanVar(value=os.path.exists(STARTUP_LNK_PATH))
        self.autostart_switch = ctk.CTkSwitch(
            self.form_frame, text="Bilgisayar Açıldığında Otomatik Başlat",
            variable=self.autostart_var, command=self.toggle_autostart
        )
        self.autostart_switch.pack(pady=15, padx=15, anchor="w")
        
        # Buttons Frame
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.pack(fill="x", padx=30, pady=15)
        
        # Save Button
        self.btn_save = ctk.CTkButton(
            self.btn_frame, text="Ayarları Kaydet", 
            command=self.save_settings, fg_color="#2c3e50", hover_color="#34495e"
        )
        self.btn_save.pack(side="left", fill="x", expand=True, padx=5)
        
        # Start/Stop Camera Button
        self.btn_camera = ctk.CTkButton(
            self.btn_frame, text="Kamerayı Başlat", 
            command=self.toggle_camera, fg_color="#27ae60", hover_color="#2ecc71"
        )
        self.btn_camera.pack(side="right", fill="x", expand=True, padx=5)
        
        # Status Bar
        self.status_bar = ctk.CTkLabel(
            self, text="Durum: Kontrol ediliyor...", 
            font=ctk.CTkFont(size=12, slant="italic")
        )
        self.status_bar.pack(pady=10)
        
        # Check process status periodically
        self.update_status()

        # Uninstall Button
        self.btn_uninstall = ctk.CTkButton(
            self, text="Uygulamayı Bilgisayardan Kaldır", 
            command=self.uninstall_application, fg_color="#c0392b", hover_color="#e74c3c"
        )
        self.btn_uninstall.pack(pady=10)

    def create_input(self, label_text, env_key):
        row = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=8)
        
        lbl = ctk.CTkLabel(row, text=label_text, width=250, anchor="w")
        lbl.pack(side="left")
        
        entry = ctk.CTkEntry(row)
        entry.insert(0, self.config_data.get(env_key, ""))
        entry.pack(side="right", fill="x", expand=True)
        self.entries[env_key] = entry

    def save_settings(self):
        new_config = {}
        for key, entry in self.entries.items():
            new_config[key] = entry.get().strip()
            
        new_config["ACTIVE_HOURS_START"] = self.entry_start.get().strip()
        new_config["ACTIVE_HOURS_END"] = self.entry_end.get().strip()
        
        # Save to .env
        save_env(new_config)
        messagebox.showinfo("Başarılı", "Ayarlar başarıyla kaydedildi!")

    def is_camera_running(self):
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                name = proc.info['name']
                cmd = proc.info['cmdline']
                if name and "GuvenlikKamerasi.exe" in name:
                    return proc
                if cmd and any("main.py" in c for c in cmd):
                    return proc
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return None

    def update_status(self):
        proc = self.is_camera_running()
        if proc:
            self.status_bar.configure(text="Durum: Kamera Aktif (Çalışıyor)", text_color="#2ecc71")
            self.btn_camera.configure(text="Kamerayı Durdur", fg_color="#c0392b", hover_color="#e74c3c")
        else:
            self.status_bar.configure(text="Durum: Kamera Pasif (Kapalı)", text_color="#95a5a6")
            self.btn_camera.configure(text="Kamerayı Başlat", fg_color="#27ae60", hover_color="#2ecc71")
            
        # Schedule next check
        self.after(2000, self.update_status)

    def toggle_camera(self):
        proc = self.is_camera_running()
        if proc:
            # Terminate process
            try:
                proc.terminate()
                messagebox.showinfo("Bilgi", "Kamera uygulaması durduruldu.")
            except Exception as e:
                messagebox.showerror("Hata", f"Uygulama durdurulurken hata oluştu: {e}")
        else:
            # Check if running as frozen exe or from source
            is_frozen = getattr(sys, 'frozen', False)
            if is_frozen or not os.path.exists("main.py"):
                # Run the compiled executable
                exe_path = os.path.join(WORKING_DIR, "GuvenlikKamerasi.exe")
                if not os.path.exists(exe_path):
                    messagebox.showerror("Hata", "GuvenlikKamerasi.exe bulunamadı!")
                    return
                try:
                    subprocess.Popen(
                        [exe_path],
                        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
                        cwd=WORKING_DIR
                    )
                    messagebox.showinfo("Bilgi", "Kamera uygulaması arka planda başlatıldı.")
                except Exception as e:
                    messagebox.showerror("Hata", f"Uygulama başlatılırken hata oluştu: {e}")
            else:
                # Start process in background using .venv python
                python_path = os.path.join(".venv", "Scripts", "python.exe")
                if not os.path.exists(python_path):
                    python_path = "python"
                    
                try:
                    subprocess.Popen(
                        [python_path, "main.py"],
                        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
                        cwd=WORKING_DIR
                    )
                    messagebox.showinfo("Bilgi", "Kamera uygulaması arka planda başlatıldı.")
                except Exception as e:
                    messagebox.showerror("Hata", f"Uygulama başlatılırken hata oluştu: {e}")
        self.update_status()

    def toggle_autostart(self):
        checked = self.autostart_var.get()
        if checked:
            # Create startup shortcut pointing to GuvenlikKamerasi.exe or launch.vbs
            is_frozen = getattr(sys, 'frozen', False)
            target_path = os.path.join(WORKING_DIR, "GuvenlikKamerasi.exe") if (is_frozen or not os.path.exists("launch.vbs")) else LAUNCH_VBS_PATH
            target_working_dir = WORKING_DIR
            
            try:
                powershell_script = f"""
                $WshShell = New-Object -ComObject WScript.Shell
                $Shortcut = $WshShell.CreateShortcut("{STARTUP_LNK_PATH}")
                """
                if target_path.endswith(".exe"):
                    powershell_script += f"""
                    $Shortcut.TargetPath = "{target_path}"
                    """
                else:
                    powershell_script += f"""
                    $Shortcut.TargetPath = "wscript.exe"
                    $Shortcut.Arguments = '"{target_path}"'
                    """
                powershell_script += f"""
                $Shortcut.WorkingDirectory = "{target_working_dir}"
                $Shortcut.Save()
                """
                subprocess.run(["powershell", "-Command", powershell_script], check=True)
                messagebox.showinfo("Başarılı", "Otomatik başlatma kısayolu oluşturuldu.")
            except Exception as e:
                messagebox.showerror("Hata", f"Kısayol oluşturulurken hata oluştu: {e}")
                self.autostart_var.set(False)
        else:
            # Remove startup shortcut
            try:
                if os.path.exists(STARTUP_LNK_PATH):
                    os.remove(STARTUP_LNK_PATH)
                    messagebox.showinfo("Başarılı", "Otomatik başlatma kısayolu kaldırıldı.")
            except Exception as e:
                messagebox.showerror("Hata", f"Kısayol silinirken hata oluştu: {e}")
                self.autostart_var.set(True)

    def uninstall_application(self):
        confirm = messagebox.askyesno(
            "Uygulamayı Kaldır", 
            "Uygulamayı bilgisayardan kaldırmak istediğinize emin misiniz?\n\n"
            "Bu işlem:\n"
            "1. Çalışan kamera arka plan işlemini sonlandıracak.\n"
            "2. Windows başlangıç klasöründeki otomatik başlatma kısayolunu silecek.\n"
            "3. Ayarlar dosyasındaki token ve kimlik bilgilerinizi sıfırlayacaktır."
        )
        if not confirm:
            return
            
        # 1. Stop camera process if running
        proc = self.is_camera_running()
        if proc:
            try:
                proc.terminate()
            except Exception:
                pass
                
        # 2. Remove startup shortcut
        try:
            if os.path.exists(STARTUP_LNK_PATH):
                os.remove(STARTUP_LNK_PATH)
        except Exception:
            pass
            
        # 3. Restore .env to clean state/placeholder
        try:
            placeholder_config = {
                "TELEGRAM_BOT_TOKEN": "your_telegram_bot_token_here",
                "TELEGRAM_CHAT_ID": "your_telegram_chat_id_here",
                "DETECTION_COOLDOWN_SECONDS": "30",
                "CAMERA_INDEX": "0",
                "PROCESS_FPS": "1.0",
                "MOTION_THRESHOLD": "1000",
                "ACTIVE_HOURS_START": "0",
                "ACTIVE_HOURS_END": "24"
            }
            save_env(placeholder_config)
        except Exception:
            pass
            
        messagebox.showinfo(
            "Kaldırıldı", 
            "Otomatik başlatma kısayolu silindi, arka plan işlemleri durduruldu ve ayarlar sıfırlandı.\n\n"
            "Uygulama dosyalarını tamamen kaldırmak için bu proje klasörünü çöp kutusuna taşıyabilirsiniz."
        )
        self.destroy()


if __name__ == "__main__":
    app = CameraGUI()
    app.mainloop()
