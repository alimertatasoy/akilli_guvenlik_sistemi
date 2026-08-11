import os
import sys
import shutil
import subprocess
import threading
import time
import customtkinter as ctk
from tkinter import messagebox, filedialog

# Fix TCL/TK library path for Laragon Python environment
os.environ["TCL_LIBRARY"] = r"C:\laragon\bin\python\python-3.13\tcl\tcl8.6"
os.environ["TK_LIBRARY"] = r"C:\laragon\bin\python\python-3.13\tcl\tk8.6"

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# Default installation directory
DEFAULT_INSTALL_DIR = os.path.join(
    os.getenv("LOCALAPPDATA", os.path.expanduser("~")),
    "AkilliGuvenlikSistemi"
)

# Helper to find resources bundled with PyInstaller
def get_resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.abspath(relative_path)

class InstallerGUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Akıllı Güvenlik Sistemi - Kurulum Sihirbazı")
        self.geometry("600x450")
        self.resizable(False, False)
        
        self.install_path = DEFAULT_INSTALL_DIR
        
        # Frame Container
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # State tracker
        self.current_step = 1
        
        # Show Step 1: Welcome
        self.show_welcome_screen()
        
    def clear_frame(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()

    def show_welcome_screen(self):
        self.clear_frame()
        
        # Welcome Title
        lbl_welcome = ctk.CTkLabel(
            self.main_frame, text="Akıllı Güvenlik Sistemi Kurulumu",
            font=ctk.CTkFont(size=22, weight="bold")
        )
        lbl_welcome.pack(pady=30)
        
        lbl_desc = ctk.CTkLabel(
            self.main_frame, 
            text="Bu sihirbaz, Akıllı Güvenlik Sistemi yazılımını bilgisayarınıza kuracaktır.\n\n"
                 "Kurulum tamamlandığında masaüstünüze sistem ayarlarını ve kontrollerini\n"
                 "yönetebileceğiniz bir 'Güvenlik Ayarları' kısayolu eklenecektir.\n\n"
                 "Devam etmek için lütfen İleri butonuna tıklayın.",
            font=ctk.CTkFont(size=13), justify="center"
        )
        lbl_desc.pack(pady=10)
        
        # Controls Frame
        ctrl_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        ctrl_frame.pack(fill="x", side="bottom", pady=20)
        
        btn_cancel = ctk.CTkButton(ctrl_frame, text="İptal", command=self.quit, fg_color="#34495e", hover_color="#2c3e50")
        btn_cancel.pack(side="left", padx=10)
        
        btn_next = ctk.CTkButton(ctrl_frame, text="İleri", command=self.show_path_screen)
        btn_next.pack(side="right", padx=10)

    def show_path_screen(self):
        self.clear_frame()
        
        lbl_title = ctk.CTkLabel(
            self.main_frame, text="Kurulum Dizini Seçin",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        lbl_title.pack(pady=20)
        
        lbl_desc = ctk.CTkLabel(
            self.main_frame,
            text="Uygulama aşağıdaki klasöre kurulacaktır. Farklı bir klasör seçmek için Gözat butonuna tıklayın.",
            justify="left", anchor="w"
        )
        lbl_desc.pack(fill="x", padx=20, pady=10)
        
        # Path selection row
        path_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        path_frame.pack(fill="x", padx=20, pady=10)
        
        self.path_entry = ctk.CTkEntry(path_frame)
        self.path_entry.insert(0, self.install_path)
        self.path_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        btn_browse = ctk.CTkButton(path_frame, text="Gözat...", width=80, command=self.browse_folder)
        btn_browse.pack(side="right")
        
        # Controls Frame
        ctrl_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        ctrl_frame.pack(fill="x", side="bottom", pady=20)
        
        btn_back = ctk.CTkButton(ctrl_frame, text="Geri", command=self.show_welcome_screen, fg_color="#34495e", hover_color="#2c3e50")
        btn_back.pack(side="left", padx=10)
        
        btn_next = ctk.CTkButton(ctrl_frame, text="Kur", command=self.start_installation)
        btn_next.pack(side="right", padx=10)

    def browse_folder(self):
        selected = filedialog.askdirectory(initialdir=self.install_path)
        if selected:
            self.install_path = os.path.abspath(selected)
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, self.install_path)

    def start_installation(self):
        self.install_path = self.path_entry.get().strip()
        if not self.install_path:
            messagebox.showerror("Hata", "Lütfen geçerli bir kurulum dizini girin.")
            return
            
        self.clear_frame()
        
        lbl_title = ctk.CTkLabel(
            self.main_frame, text="Kuruluyor...",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        lbl_title.pack(pady=30)
        
        self.progress = ctk.CTkProgressBar(self.main_frame, width=400)
        self.progress.pack(pady=20)
        self.progress.set(0.0)
        
        self.lbl_status = ctk.CTkLabel(self.main_frame, text="Kurulum dosyaları hazırlanıyor...", font=ctk.CTkFont(size=12))
        self.lbl_status.pack(pady=10)
        
        # Run copy operation in background thread
        threading.Thread(target=self.run_install_thread, daemon=True).start()

    def run_install_thread(self):
        try:
            # 1. Create installation directory
            os.makedirs(self.install_path, exist_ok=True)
            self.progress.set(0.2)
            self.lbl_status.configure(text="Klasör yapısı oluşturuluyor...")
            time.sleep(0.5)
            
            # Files to extract
            files = [
                ("GuvenlikKamerasi.exe", "GuvenlikKamerasi.exe"),
                ("Ayarlar.exe", "GuvenlikAyarlari.exe"),
                (".env", ".env"),
                ("BeniOku.html", "BeniOku.html"),
                ("security_icon.ico", "security_icon.ico")
            ]
            
            total_files = len(files)
            for i, (src_name, dst_name) in enumerate(files):
                src_path = get_resource_path(src_name)
                dst_path = os.path.join(self.install_path, dst_name)
                
                self.lbl_status.configure(text=f"Dosya kopyalanıyor: {dst_name}...")
                if os.path.exists(src_path):
                    shutil.copy2(src_path, dst_path)
                else:
                    # Fallback for dev mode
                    # Search inside Hazir_Paket/
                    fallback_path = os.path.join("Hazir_Paket", src_name)
                    if os.path.exists(fallback_path):
                        shutil.copy2(fallback_path, dst_path)
                    elif src_name == "security_icon.ico" and os.path.exists("security_icon.ico"):
                        shutil.copy2("security_icon.ico", dst_path)
                        
                progress_step = 0.2 + (0.6 * ((i + 1) / total_files))
                self.progress.set(progress_step)
                time.sleep(0.3)
                
            # 3. Create shortcut on Desktop
            self.lbl_status.configure(text="Masaüstü kısayolu oluşturuluyor...")
            desktop = os.path.join(os.path.expanduser("~"), "Desktop")
            shortcut_path = os.path.join(desktop, "Güvenlik Ayarları.lnk")
            target_exe = os.path.join(self.install_path, "GuvenlikAyarlari.exe")
            icon_path = os.path.join(self.install_path, "security_icon.ico")
            
            powershell_script = f"""
            $WshShell = New-Object -ComObject WScript.Shell
            $Shortcut = $WshShell.CreateShortcut("{shortcut_path}")
            $Shortcut.TargetPath = "{target_exe}"
            $Shortcut.IconLocation = "{icon_path}"
            $Shortcut.WorkingDirectory = "{self.install_path}"
            $Shortcut.Save()
            """
            subprocess.run(["powershell", "-Command", powershell_script], check=True)
            
            self.progress.set(1.0)
            self.lbl_status.configure(text="Kurulum başarıyla tamamlandı!")
            time.sleep(0.5)
            
            self.after(50, self.show_finished_screen)
            
        except Exception as e:
            messagebox.showerror("Hata", f"Kurulum sırasında bir hata oluştu: {e}")
            self.show_path_screen()

    def show_finished_screen(self):
        self.clear_frame()
        
        lbl_title = ctk.CTkLabel(
            self.main_frame, text="Kurulum Tamamlandı!",
            font=ctk.CTkFont(size=22, weight="bold"), text_color="#2ecc71"
        )
        lbl_title.pack(pady=30)
        
        lbl_desc = ctk.CTkLabel(
            self.main_frame,
            text="Akıllı Güvenlik Sistemi bilgisayarınıza başarıyla kuruldu.\n\n"
                 "Ayarları yapılandırmak ve kamerayı çalıştırmak için masaüstünüzde oluşturulan\n"
                 "'Güvenlik Ayarları' kısayolunu kullanabilirsiniz.",
            justify="center"
        )
        lbl_desc.pack(pady=10)
        
        self.launch_app_var = ctk.BooleanVar(value=True)
        self.chk_launch = ctk.CTkCheckBox(self.main_frame, text="Uygulamayı Şimdi Başlat", variable=self.launch_app_var)
        self.chk_launch.pack(pady=15)
        
        # Controls Frame
        ctrl_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        ctrl_frame.pack(fill="x", side="bottom", pady=20)
        
        btn_finish = ctk.CTkButton(ctrl_frame, text="Bitir", command=self.finish_installation)
        btn_finish.pack(side="right", padx=10)

    def finish_installation(self):
        if self.launch_app_var.get():
            target_exe = os.path.join(self.install_path, "GuvenlikAyarlari.exe")
            try:
                subprocess.Popen([target_exe], cwd=self.install_path)
            except Exception:
                pass
        self.quit()

if __name__ == "__main__":
    app = InstallerGUI()
    app.mainloop()
