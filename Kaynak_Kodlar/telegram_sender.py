import io
import os
import time
import logging
import threading
import requests
import uuid
import config

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def send_telegram_message(text, parse_mode="Markdown", reply_markup=None):
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        logging.warning("Telegram Bot Token or Chat ID not configured. Message skipped.")
        return False
    
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": config.TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": parse_mode
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    
    try:
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            logging.info("Telegram message sent successfully.")
            return True
        else:
            logging.error(f"Failed to send Telegram message: {response.text}")
    except Exception as e:
        logging.error(f"Error sending Telegram message: {e}")
    return False

def send_telegram_photo(photo_bytes, caption=""):
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        logging.warning("Telegram Bot Token or Chat ID not configured. Photo skipped.")
        return False
    
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendPhoto"
    files = {'photo': ('capture.jpg', photo_bytes, 'image/jpeg')}
    payload = {
        "chat_id": config.TELEGRAM_CHAT_ID,
        "caption": caption
    }
    
    try:
        response = requests.post(url, data=payload, files=files, timeout=15)
        if response.status_code == 200:
            logging.info("Telegram photo sent successfully.")
            return True
        else:
            logging.error(f"Failed to send Telegram photo: {response.text}")
    except Exception as e:
        logging.error(f"Error sending Telegram photo: {e}")
    return False

def get_system_info():
    import socket
    import getpass
    import platform
    import requests
    import psutil
    
    # 1. Hostname and Username
    hostname = socket.gethostname()
    username = getpass.getuser()
    os_name = platform.system()
    os_release = platform.release()
    
    # 2. Local IP
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
    except Exception:
        local_ip = "127.0.0.1"
    finally:
        s.close()
        
    # 3. External IP
    try:
        external_ip = requests.get("https://api.ipify.org", timeout=5).text.strip()
    except Exception:
        external_ip = "Bilinmiyor"
        
    # 4. System Load & Usage
    cpu_percent = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory()
    root_path = os.path.abspath(os.sep)
    disk = psutil.disk_usage(root_path)
    
    # Uptime
    boot_time = psutil.boot_time()
    uptime_seconds = time.time() - boot_time
    uptime_hours = int(uptime_seconds // 3600)
    uptime_minutes = int((uptime_seconds % 3600) // 60)
    
    # Battery / Power status
    battery = psutil.sensors_battery()
    if battery is not None:
        plugged = battery.power_plugged
        percent = battery.percent
        power_status = "🔌 Şarjda (Prizde)" if plugged else "🔋 Pilde (Fişten Çıkarılmış! Elektrik kesintisi olabilir! ⚠️)"
        battery_text = f"{power_status} [Pil Seviyesi: %{percent}]"
    else:
        battery_text = "🔌 Prizden Güç Alıyor (Batarya Yok/Masaüstü Cihaz)"
    
    info_text = (
        f"🖥️ *SİSTEM BİLGİLERİ*\n"
        f"👤 Kullanıcı: `{username}`\n"
        f"📛 Cihaz Adı: `{hostname}`\n"
        f"💻 İşletim Sistemi: `{os_name} {os_release}`\n"
        f"⚡ Güç Durumu: {battery_text}\n"
        f"⏱️ Çalışma Süresi: `{uptime_hours} saat {uptime_minutes} dk`\n\n"
        
        f"🔌 *AĞ BİLGİLERİ (Uzak Masaüstü/VNC)*\n"
        f"🌐 Dış IP (WAN): `{external_ip}`\n"
        f"📶 Yerel IP (Wi-Fi/LAN): `{local_ip}`\n\n"
        
        f"📊 *KAYNAK KULLANIMI*\n"
        f"🧠 İşlemci (CPU): `%{cpu_percent}`\n"
        f"💾 Bellek (RAM): `%{ram.percent}` ({ram.used // (1024**2)}MB / {ram.total // (1024**2)}MB)\n"
        f"💽 Depolama (Disk): `%{disk.percent}` ({disk.free // (1024**3)}GB boş / {disk.total // (1024**3)}GB)"
    )
    return info_text

def run_speedtest_async():
    def task():
        try:
            import speedtest
            send_telegram_message("⏳ İnternet hız testi başladı, sunucu aranıyor ve ölçülüyor (yaklaşık 20-30 saniye sürebilir)...")
            st = speedtest.Speedtest()
            st.get_best_server()
            download_speed = st.download() / 1_000_000
            upload_speed = st.upload() / 1_000_000
            ping = st.results.ping
            
            result_text = (
                f"🚀 *İNTERNET HIZ TESTİ SONUÇLARI*\n"
                f"📥 İndirme (Download): `{download_speed:.2f} Mbps`\n"
                f"📤 Yükleme (Upload): `{upload_speed:.2f} Mbps`\n"
                f"⚡ Ping: `{ping:.1f} ms`"
            )
            send_telegram_message(result_text)
        except Exception as e:
            logging.error(f"Speedtest failed: {e}")
            send_telegram_message("❌ Hız testi gerçekleştirilemedi. Lütfen daha sonra tekrar deneyin.")

    threading.Thread(target=task, daemon=True).start()

def record_and_send_voice_async():
    def task():
        try:
            import sounddevice as sd
            import soundfile as sf
            import os
            
            send_telegram_message("🎙️ Ortam sesi kaydediliyor (5 saniye)...")
            
            duration = 5  # seconds
            fs = 44100  # Sample rate
            recording = sd.rec(int(duration * fs), samplerate=fs, channels=1)
            sd.wait()
            
            filename = "temp_voice_capture.wav"
            sf.write(filename, recording, fs)
            
            url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendVoice"
            with open(filename, 'rb') as voice_file:
                files = {'voice': (filename, voice_file, 'audio/wav')}
                payload = {
                    "chat_id": config.TELEGRAM_CHAT_ID,
                    "caption": f"🎙️ Ortam Sesi Kaydı\nSaat: {time.strftime('%H:%M:%S')}"
                }
                response = requests.post(url, data=payload, files=files, timeout=20)
                
            if os.path.exists(filename):
                os.remove(filename)
                
            if response.status_code == 200:
                logging.info("Telegram voice message sent successfully.")
            else:
                logging.error(f"Failed to send Telegram voice message: {response.text}")
                send_telegram_message("❌ Ses kaydı gönderilemedi.")
        except Exception as e:
            logging.error(f"Failed to record/send audio: {e}")
            send_telegram_message(f"❌ Ses kaydı alınırken hata oluştu: {e}")

    threading.Thread(target=task, daemon=True).start()

def speak_text_async(text_to_say):
    def task():
        import os
        import platform
        try:
            logging.info(f"Speaking: {text_to_say}")
            current_os = platform.system()
            if current_os == "Darwin":
                escaped = text_to_say.replace('"', '\\"')
                res = os.system(f'say -v Yelda "{escaped}"')
                if res != 0:
                    os.system(f'say "{escaped}"')
            elif current_os == "Windows":
                escaped = text_to_say.replace("'", "''")
                os.system(f"powershell -Command \"(New-Object -ComObject SAPI.SpVoice).Speak('{escaped}')\"")
            send_telegram_message(f"🔊 Metin seslendirildi: \"{text_to_say}\"")
        except Exception as e:
            logging.error(f"Failed to speak text: {e}")
            send_telegram_message(f"❌ Metin seslendirilirken hata oluştu: {e}")

    threading.Thread(target=task, daemon=True).start()

def play_siren_async():
    def task():
        try:
            import numpy as np
            import sounddevice as sd
            send_telegram_message("🚨 Siren çalınıyor...")
            fs = 44100
            duration = 4.0
            t = np.linspace(0, duration, int(fs * duration), endpoint=False)
            frequencies = 700 + 300 * np.sin(2 * np.pi * 2.5 * t)
            phase = 2 * np.pi * np.cumsum(frequencies) / fs
            signal = np.sin(phase) * 0.6
            sd.play(signal, fs)
            sd.wait()
            send_telegram_message("✅ Siren çalma tamamlandı.")
        except Exception as e:
            logging.error(f"Siren failed: {e}")
            send_telegram_message("❌ Siren çalınırken hata oluştu.")

    threading.Thread(target=task, daemon=True).start()

def run_power_command(command_type):
    import os
    import time
    import platform
    current_os = platform.system()
    if command_type == "shutdown":
        send_telegram_message("🔌 Bilgisayar kapatılıyor...")
        time.sleep(2)
        if current_os == "Darwin":
            os.system("osascript -e 'tell app \"System Events\" to shut down'")
        elif current_os == "Windows":
            os.system("shutdown /s /t 1")
    elif command_type == "restart":
        send_telegram_message("🔄 Bilgisayar yeniden başlatılıyor...")
        time.sleep(2)
        if current_os == "Darwin":
            os.system("osascript -e 'tell app \"System Events\" to restart'")
        elif current_os == "Windows":
            os.system("shutdown /r /t 1")

def download_and_play_voice(file_id):
    def task():
        import os
        try:
            url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/getFile"
            r = requests.get(url, params={"file_id": file_id}, timeout=10)
            if r.status_code != 200:
                logging.error(f"Failed to getFile: {r.text}")
                send_telegram_message("❌ Ses dosyası bilgisi Telegram'dan alınamadı.")
                return
                
            file_data = r.json()
            if not file_data.get("ok"):
                logging.error(f"getFile returned ok=False: {file_data}")
                send_telegram_message("❌ Ses dosyası bilgisi alınamadı.")
                return
                
            file_path = file_data["result"]["file_path"]
            
            download_url = f"https://api.telegram.org/file/bot{config.TELEGRAM_BOT_TOKEN}/{file_path}"
            r_file = requests.get(download_url, timeout=30)
            if r_file.status_code != 200:
                logging.error(f"Failed to download file: {r_file.status_code}")
                send_telegram_message("❌ Ses dosyası indirilemedi.")
                return
                
            ext = os.path.splitext(file_path)[1]
            if not ext:
                ext = ".ogg"
            filename = f"temp_recv_voice{ext}"
            
            with open(filename, "wb") as f:
                f.write(r_file.content)
                
            send_telegram_message("🔊 Ses kaydı hoparlörden çalınıyor...")
            
            import soundfile as sf
            import sounddevice as sd
            data, fs = sf.read(filename)
            sd.play(data, fs)
            sd.wait()
            
            if os.path.exists(filename):
                os.remove(filename)
                
            send_telegram_message("✅ Ses kaydı çalma tamamlandı.")
        except Exception as e:
            logging.error(f"Failed to download/play voice: {e}")
            send_telegram_message(f"❌ Ses kaydı çalınırken hata oluştu: {e}")

    threading.Thread(target=task, daemon=True).start()

def send_telegram_document(file_path, caption=""):
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        logging.warning("Telegram Bot Token or Chat ID not configured. Document skipped.")
        return False
    
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendDocument"
    try:
        with open(file_path, 'rb') as doc_file:
            files = {'document': doc_file}
            payload = {
                "chat_id": config.TELEGRAM_CHAT_ID,
                "caption": caption
            }
            response = requests.post(url, data=payload, files=files, timeout=30)
            if response.status_code == 200:
                logging.info("Telegram document sent successfully.")
                return True
            else:
                logging.error(f"Failed to send Telegram document: {response.text}")
    except Exception as e:
        logging.error(f"Error sending Telegram document: {e}")
    return False

def download_and_save_document(file_id, file_name):
    def task():
        import os
        try:
            save_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "received_files")
            if not os.path.exists(save_dir):
                os.makedirs(save_dir, exist_ok=True)
            
            clean_name = os.path.basename(file_name)
            target_path = os.path.join(save_dir, clean_name)
            
            send_telegram_message(f"📥 `{clean_name}` dosyası indiriliyor...")
            
            url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/getFile"
            r = requests.get(url, params={"file_id": file_id}, timeout=10)
            if r.status_code != 200:
                send_telegram_message("❌ Dosya bilgisi Telegram'dan alınamadı.")
                return
                
            file_data = r.json()
            if not file_data.get("ok"):
                send_telegram_message("❌ Dosya bilgisi alınamadı.")
                return
                
            file_path = file_data["result"]["file_path"]
            download_url = f"https://api.telegram.org/file/bot{config.TELEGRAM_BOT_TOKEN}/{file_path}"
            
            r_file = requests.get(download_url, timeout=60)
            if r_file.status_code == 200:
                with open(target_path, "wb") as f:
                    f.write(r_file.content)
                send_telegram_message(f"✅ Dosya başarıyla kaydedildi:\n📍 Yol: `{target_path}`")
            else:
                send_telegram_message(f"❌ Dosya indirilirken hata oluştu: HTTP {r_file.status_code}")
        except Exception as e:
            logging.error(f"Failed to save document: {e}")
            send_telegram_message(f"❌ Dosya kaydedilirken hata oluştu: {e}")

    threading.Thread(target=task, daemon=True).start()

path_cache = {}

def get_path_id(path):
    import os
    path = os.path.abspath(path)
    for pid, ppath in path_cache.items():
        if ppath == path:
            return pid
    pid = str(uuid.uuid4())[:8]
    path_cache[pid] = path
    return pid

def get_path_by_id(pid):
    return path_cache.get(pid)

def answer_callback_query(callback_query_id, text=None, show_alert=False):
    if not config.TELEGRAM_BOT_TOKEN:
        return
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/answerCallbackQuery"
    payload = {"callback_query_id": callback_query_id}
    if text:
        payload["text"] = text
        payload["show_alert"] = show_alert
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        logging.error(f"Error answering callback query: {e}")

def edit_telegram_message(message_id, text, reply_markup=None, parse_mode="HTML"):
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        return False
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/editMessageText"
    payload = {
        "chat_id": config.TELEGRAM_CHAT_ID,
        "message_id": message_id,
        "text": text,
        "parse_mode": parse_mode
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        response = requests.post(url, json=payload, timeout=15)
        return response.status_code == 200
    except Exception as e:
        logging.error(f"Error editing Telegram message: {e}")
    return False

def build_explorer_markup(directory_path, page=0):
    import os
    directory_path = os.path.abspath(directory_path)
    safe_dir_path = directory_path.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    
    if not os.path.exists(directory_path) or not os.path.isdir(directory_path):
        text = f"❌ Belirtilen klasör bulunamadı veya klasör değil: <code>{safe_dir_path}</code>"
        return text, None
        
    try:
        items = os.listdir(directory_path)
        
        folders = []
        files = []
        for item in items:
            item_path = os.path.join(directory_path, item)
            if os.path.isdir(item_path):
                folders.append(item)
            else:
                files.append(item)
                
        folders.sort()
        files.sort()
        
        all_items = [(f"📁 {f}/", os.path.join(directory_path, f), True) for f in folders] + \
                    [(f"📄 {f}", os.path.join(directory_path, f), False) for f in files]
        
        total_items = len(all_items)
        items_per_page = 6
        total_pages = (total_items + items_per_page - 1) // items_per_page
        
        if total_pages == 0:
            total_pages = 1
        if page < 0:
            page = 0
        if page >= total_pages:
            page = total_pages - 1
            
        start_idx = page * items_per_page
        end_idx = min(start_idx + items_per_page, total_items)
        page_items = all_items[start_idx:end_idx]
        
        text_lines = [f"📂 <b>Konum:</b> <code>{safe_dir_path}</code>\n"]
        if total_items == 0:
            text_lines.append("<i>Bu klasör boş.</i>")
        else:
            text_lines.append(f"İçerik listeleniyor ({start_idx+1}-{end_idx} / {total_items}):")
            for idx, (display_name, abs_path, is_dir) in enumerate(page_items):
                safe_name = display_name.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                text_lines.append(f"{start_idx + idx + 1}. {safe_name}")
                
        keyboard = []
        
        for idx, (display_name, abs_path, is_dir) in enumerate(page_items):
            pid = get_path_id(abs_path)
            label_name = display_name
            if len(label_name) > 25:
                prefix = display_name[:2]
                rest = display_name[2:]
                label_name = prefix + rest[:15] + "..." + rest[-6:]
                
            callback_data = f"nav_dir:{pid}" if is_dir else f"sel_file:{pid}"
            keyboard.append([{"text": label_name, "callback_data": callback_data}])
            
        pag_row = []
        dir_id = get_path_id(directory_path)
        if page > 0:
            pag_row.append({"text": "◀️ Önceki", "callback_data": f"page:{dir_id}:{page-1}"})
        if total_pages > 1:
            pag_row.append({"text": f"{page+1}/{total_pages}", "callback_data": "noop"})
        if page < total_pages - 1:
            pag_row.append({"text": "Sonraki ▶️", "callback_data": f"page:{dir_id}:{page+1}"})
            
        if pag_row:
            keyboard.append(pag_row)
            
        parent_dir = os.path.dirname(directory_path)
        if parent_dir and parent_dir != directory_path:
            parent_id = get_path_id(parent_dir)
            keyboard.append([{"text": "⬅️ Üst Klasör", "callback_data": f"nav_dir:{parent_id}"}])
            
        reply_markup = {"inline_keyboard": keyboard}
        return "\n".join(text_lines), reply_markup
    except Exception as e:
        safe_err = str(e).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        return f"❌ Klasör okunurken hata oluştu: {safe_err}", None

def build_file_detail_markup(file_path):
    import os
    file_path = os.path.abspath(file_path)
    safe_name = os.path.basename(file_path).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    safe_dir = os.path.dirname(file_path).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    
    if not os.path.exists(file_path):
        return "❌ Dosya bulunamadı.", None
        
    size_bytes = os.path.getsize(file_path)
    size_kb = size_bytes / 1024
    if size_kb > 1024:
        size_str = f"{size_kb / 1024:.2f} MB"
    else:
        size_str = f"{size_kb:.1f} KB"
        
    text = (
        f"📄 <b>Dosya Bilgileri</b>\n\n"
        f"<b>Adı:</b> <code>{safe_name}</code>\n"
        f"<b>Boyut:</b> <code>{size_str}</code>\n"
        f"<b>Konum:</b> <code>{safe_dir}</code>"
    )
    
    file_id_str = get_path_id(file_path)
    parent_dir_id = get_path_id(os.path.dirname(file_path))
    
    keyboard = []
    if size_bytes < 50 * 1024 * 1024:
        keyboard.append([{"text": "📥 İndir", "callback_data": f"dl_file:{file_id_str}"}])
    else:
        keyboard.append([{"text": "⚠️ Çok Büyük (>50MB)", "callback_data": "noop"}])
        
    keyboard.append([{"text": "🔙 Geri Dön", "callback_data": f"nav_dir:{parent_dir_id}"}])
    
    reply_markup = {"inline_keyboard": keyboard}
    return text, reply_markup

def list_files(directory_path=None):
    import os
    if not directory_path:
        directory_path = os.path.dirname(os.path.abspath(__file__))
    else:
        directory_path = os.path.abspath(directory_path)
        
    safe_dir_path = directory_path.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    
    if not os.path.exists(directory_path):
        return f"❌ Belirtilen klasör bulunamadı: <code>{safe_dir_path}</code>"
    if not os.path.isdir(directory_path):
        return f"❌ Belirtilen yol bir klasör değil: <code>{safe_dir_path}</code>"
        
    try:
        items = os.listdir(directory_path)
        if not items:
            return f"📂 <code>{safe_dir_path}</code> klasörü boş."
            
        folders = []
        files = []
        for item in items:
            item_path = os.path.join(directory_path, item)
            safe_item = item.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            if os.path.isdir(item_path):
                folders.append(f"📁 <code>{safe_item}/</code>")
            else:
                size_kb = os.path.getsize(item_path) / 1024
                files.append(f"📄 <code>{safe_item}</code> ({size_kb:.1f} KB)")
                
        folders.sort()
        files.sort()
        
        output = [f"📂 <b>Dizin:</b> <code>{safe_dir_path}</code>\n"]
        if folders:
            output.append("<b>Klasörler:</b>")
            output.extend(folders)
            output.append("")
        if files:
            output.append("<b>Dosyalar:</b>")
            output.extend(files)
            
        return "\n".join(output)
    except Exception as e:
        safe_err = str(e).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        return f"❌ Klasör listelenirken hata oluştu: {safe_err}"

def get_file_to_send(file_path):
    import os
    file_path = os.path.abspath(file_path)
    if not os.path.exists(file_path):
        send_telegram_message(f"❌ Dosya bulunamadı: `{file_path}`")
        return
    if os.path.isdir(file_path):
        send_telegram_message(f"❌ Belirtilen yol bir dosya değil, klasör: `{file_path}`\nKlasör listesi için `/liste [yol]` kullanabilirsiniz.")
        return
        
    size_mb = os.path.getsize(file_path) / (1024 * 1024)
    if size_mb > 50:
        send_telegram_message(f"⚠️ Dosya boyutu çok büyük: {size_mb:.1f} MB (Sınır: 50 MB)")
        return
        
    send_telegram_message(f"📤 `{os.path.basename(file_path)}` dosyası gönderiliyor ({size_mb:.2f} MB)...")
    send_telegram_document(file_path, caption=f"📄 Dosya: {os.path.basename(file_path)}")

def turn_off_screen():
    import os
    try:
        logging.info("Turning off screen...")
        os.system("powershell -Command \"(Add-Type '[DllImport(\\\"user32.dll\\\")]public static extern int SendMessage(int hWnd, int hMsg, int wParam, int lParam);' -Name a -Passthru)::SendMessage(-1, 0x0112, 0xF170, 2)\"")
        send_telegram_message("🖥️ Ekran kapatıldı. Sistem arka planda çalışmaya devam ediyor.")
    except Exception as e:
        logging.error(f"Failed to turn off screen: {e}")
        send_telegram_message(f"❌ Ekran kapatılamadı: {e}")

def turn_on_screen():
    import os
    try:
        logging.info("Waking up screen...")
        os.system("powershell -Command \"(New-Object -ComObject WScript.Shell).SendKeys('{F15}')\"")
        send_telegram_message("🖥️ Ekran uyandırıldı.")
    except Exception as e:
        logging.error(f"Failed to wake screen: {e}")
        send_telegram_message(f"❌ Ekran uyandırılamadı: {e}")

def prevent_sleep():
    import platform
    if platform.system() == "Windows":
        try:
            import ctypes
            ES_CONTINUOUS = 0x80000000
            ES_SYSTEM_REQUIRED = 0x00000001
            ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
            logging.info("Windows sleep mode prevented successfully.")
        except Exception as e:
            logging.warning(f"Failed to prevent sleep mode: {e}")

def _listen_for_commands(on_request_photo):
    logging.info("Starting Telegram command listener thread...")
    last_update_id = 0
    
    # Run getUpdates once on start to discard old commands
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/getUpdates"
    try:
        response = requests.get(url, params={"offset": -1, "timeout": 1}, timeout=5)
        if response.status_code == 200:
            data = response.json()
            if data.get("ok") and data.get("result"):
                last_update_id = data["result"][0]["update_id"]
                logging.info(f"Ignored old Telegram commands up to update ID: {last_update_id}")
    except Exception as e:
        logging.warning(f"Failed to fetch initial updates: {e}")
        
    while True:
        try:
            url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/getUpdates"
            # Use long-polling parameter 'timeout' to reduce resource consumption
            params = {
                "offset": last_update_id + 1,
                "timeout": 10,
                "allowed_updates": ["message", "callback_query"]
            }
            response = requests.get(url, params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("ok"):
                    for update in data.get("result", []):
                        last_update_id = update["update_id"]
                        
                        # Process Callback Query
                        if "callback_query" in update:
                            cb_query = update["callback_query"]
                            cb_id = cb_query["id"]
                            cb_data = cb_query.get("data", "")
                            cb_message = cb_query.get("message")
                            
                            if not cb_message:
                                answer_callback_query(cb_id)
                                continue
                                
                            chat_id = str(cb_message.get("chat", {}).get("id", ""))
                            if chat_id != str(config.TELEGRAM_CHAT_ID):
                                logging.warning(f"Unauthorized callback from Chat ID: {chat_id}")
                                answer_callback_query(cb_id, "Yetkisiz erişim!", show_alert=True)
                                continue
                                
                            msg_id = cb_message["message_id"]
                            
                            if cb_data == "noop":
                                answer_callback_query(cb_id)
                                continue
                            elif cb_data.startswith("nav_dir:"):
                                target_id = cb_data.split(":", 1)[1]
                                target_path = get_path_by_id(target_id)
                                if target_path:
                                    text, markup = build_explorer_markup(target_path, page=0)
                                    edit_telegram_message(msg_id, text, reply_markup=markup)
                                    answer_callback_query(cb_id)
                                else:
                                    answer_callback_query(cb_id, "Klasör yolu bulunamadı!", show_alert=True)
                            elif cb_data.startswith("page:"):
                                parts = cb_data.split(":")
                                dir_id = parts[1]
                                page_num = int(parts[2])
                                target_path = get_path_by_id(dir_id)
                                if target_path:
                                    text, markup = build_explorer_markup(target_path, page=page_num)
                                    edit_telegram_message(msg_id, text, reply_markup=markup)
                                    answer_callback_query(cb_id)
                                else:
                                    answer_callback_query(cb_id, "Yol bulunamadı!", show_alert=True)
                            elif cb_data.startswith("sel_file:"):
                                target_id = cb_data.split(":", 1)[1]
                                target_path = get_path_by_id(target_id)
                                if target_path:
                                    text, markup = build_file_detail_markup(target_path)
                                    edit_telegram_message(msg_id, text, reply_markup=markup)
                                    answer_callback_query(cb_id)
                                else:
                                    answer_callback_query(cb_id, "Dosya bulunamadı!", show_alert=True)
                            elif cb_data.startswith("dl_file:"):
                                target_id = cb_data.split(":", 1)[1]
                                target_path = get_path_by_id(target_id)
                                if target_path:
                                    answer_callback_query(cb_id, "Dosya gönderiliyor...")
                                    threading.Thread(target=get_file_to_send, args=(target_path,), daemon=True).start()
                                else:
                                    answer_callback_query(cb_id, "Dosya bulunamadı!", show_alert=True)
                            
                            continue
                            
                        message = update.get("message")
                        if not message:
                            continue
                            
                        chat_id = str(message.get("chat", {}).get("id", ""))
                        # Only accept commands from the configured user
                        if chat_id != str(config.TELEGRAM_CHAT_ID):
                            logging.warning(f"Unauthorized access attempt from Chat ID: {chat_id}")
                            continue
                            
                        # If a voice message or audio file is received, download and play it
                        if "voice" in message:
                            logging.info("Received voice message from Telegram.")
                            download_and_play_voice(message["voice"]["file_id"])
                            continue
                        elif "audio" in message:
                            logging.info("Received audio file from Telegram.")
                            download_and_play_voice(message["audio"]["file_id"])
                            continue
                        elif "document" in message:
                            logging.info("Received document from Telegram.")
                            doc = message["document"]
                            download_and_save_document(doc["file_id"], doc.get("file_name", "unnamed_file"))
                            continue
                            
                        text_raw = message.get("text", "").strip()
                        text = text_raw.lower()
                        # If command has bot username suffix in a group (e.g. /resim@botname), strip it
                        if "@" in text:
                            parts = text_raw.split("@", 1)
                            rest = parts[1].split(" ", 1)
                            text_raw = parts[0] + (" " + rest[1] if len(rest) > 1 else "")
                            text = text_raw.lower()

                        if text in ["/resim", "/capture", "resim"]:
                            logging.info(f"Received photo request command: {text}")
                            send_telegram_message("Görüntü yakalanıyor, lütfen bekleyin...")
                            on_request_photo()
                        elif text.startswith("/konus ") or text.startswith("konus "):
                            phrase = text_raw.split(" ", 1)[1].strip()
                            speak_text_async(phrase)
                        elif text in ["/konus", "konus"]:
                            send_telegram_message("Lütfen konuşulacak metni belirtin. Örn: `/konus Merhaba`")
                        elif text in ["/alarm", "alarm", "siren", "/siren"]:
                            logging.info(f"Received alarm command: {text}")
                            play_siren_async()
                        elif text in ["/sistem", "/sistem_bilgisi", "/ip", "sistem", "ip"]:
                            logging.info(f"Received system info request command: {text}")
                            sys_info = get_system_info()
                            send_telegram_message(sys_info)
                        elif text in ["/hiz", "/speed", "hiz", "hız"]:
                            logging.info(f"Received speedtest command: {text}")
                            run_speedtest_async()
                        elif text in ["/ses", "ses", "dinle", "/dinle"]:
                            logging.info(f"Received audio recording command: {text}")
                            record_and_send_voice_async()
                        elif text in ["/kapat", "kapat"]:
                            logging.info(f"Received shutdown command: {text}")
                            run_power_command("shutdown")
                        elif text in ["/yenidenbaslat", "yenidenbaslat", "reboot"]:
                            logging.info(f"Received restart command: {text}")
                            run_power_command("restart")
                        elif text in ["/durum", "/status", "durum"]:
                            logging.info(f"Received status check command: {text}")
                            send_telegram_message("Bot aktif ve çalışıyor! 🟢")
                        elif text in ["/ekran_kapat", "ekran kapat", "ekrankapat"]:
                            logging.info(f"Received screen off command: {text}")
                            turn_off_screen()
                        elif text in ["/ekran_ac", "ekran ac", "ekran aç", "ekranac"]:
                            logging.info(f"Received screen on command: {text}")
                            turn_on_screen()
                        elif text.startswith("/liste ") or text.startswith("liste ") or text.startswith("/ls ") or text.startswith("ls "):
                            folder = text_raw.split(" ", 1)[1].strip()
                            text_out, markup = build_explorer_markup(folder, page=0)
                            send_telegram_message(text_out, parse_mode="HTML", reply_markup=markup)
                        elif text in ["/liste", "liste", "/ls", "ls"]:
                            text_out, markup = build_explorer_markup(os.path.dirname(os.path.abspath(__file__)), page=0)
                            send_telegram_message(text_out, parse_mode="HTML", reply_markup=markup)
                        elif text.startswith("/dosya_al ") or text.startswith("dosya_al ") or text.startswith("/get ") or text.startswith("get "):
                            file_path_param = text_raw.split(" ", 1)[1].strip()
                            get_file_to_send(file_path_param)
                        elif text in ["/dosya_al", "dosya_al", "/get", "get"]:
                            send_telegram_message("Lütfen gönderilecek dosya yolunu belirtin. Örn: `/dosya_al C:\\Users\\...\\dosya.txt` veya `/dosya_al requirements.txt`")
                        elif text in ["/start", "/help", "yardim", "yardım"]:
                            send_telegram_message(
                                "Merhaba! Güvenlik Kamerası Botu aktif.\n\n"
                                "Kullanabileceğiniz komutlar:\n"
                                "/resim - O anki kamera görüntüsünü alır ve gönderir.\n"
                                "/sistem - PC'nin IP adreslerini, şarj durumunu ve kaynak durumunu gönderir.\n"
                                "/hiz - İnternet hız testi (download/upload/ping) yapar.\n"
                                "/ses - Cihazın mikrofonundan 5 saniye ses kaydı alıp gönderir.\n"
                                "/konus [mesaj] - Yazdığınız mesajı bilgisayar hoparlöründen seslendirir.\n"
                                "/alarm - Bilgisayardan yüksek sesli siren çalar.\n"
                                "/ekran_kapat - Bilgisayarın ekranını kapatır (kamera arka planda çalışmaya devam eder).\n"
                                "/ekran_ac - Bilgisayarın ekranını tekrar açar.\n"
                                "/kapat - Bilgisayarı kapatır (macOS).\n"
                                "/yenidenbaslat - Bilgisayarı yeniden başlatır (macOS).\n"
                                "/liste [yol] - Belirtilen klasördeki dosyaları listeler.\n"
                                "/dosya_al [yol] - Belirtilen dosyayı bilgisayardan çekip size gönderir.\n"
                                "/durum - Botun çalışıp çalışmadığını kontrol eder.\n\n"
                                "💡 Bota direkt dosya göndererek 'received_files' klasörüne kaydedebilirsiniz."
                            )
            elif response.status_code == 401:
                logging.error("Unauthorized: Invalid Telegram Bot Token. Command listener paused for 60s.")
                time.sleep(60)
        except requests.exceptions.RequestException as e:
            # Network issue, wait a bit before retrying
            logging.debug(f"Network error in Telegram listener: {e}")
            time.sleep(5)
        except Exception as e:
            logging.error(f"Unexpected error in Telegram listener: {e}")
            time.sleep(5)

def set_bot_commands():
    if not config.TELEGRAM_BOT_TOKEN:
        return
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/setMyCommands"
    commands = [
        {"command": "resim", "description": "O anki kamera görüntüsünü alır ve gönderir"},
        {"command": "sistem", "description": "PC IP, şarj ve kaynak durumunu gönderir"},
        {"command": "hiz", "description": "İnternet hız testi yapar"},
        {"command": "ses", "description": "Cihaz mikrofonundan 5 saniye ses kaydeder"},
        {"command": "konus", "description": "Yazdığınız mesajı hoparlörden seslendirir"},
        {"command": "alarm", "description": "Bilgisayardan yüksek sesli siren çalar"},
        {"command": "liste", "description": "Belirtilen klasördeki dosyaları listeler"},
        {"command": "dosya_al", "description": "Bilgisayardan dosya çekip gönderir"},
        {"command": "ekran_kapat", "description": "Bilgisayarın ekranını kapatır"},
        {"command": "ekran_ac", "description": "Bilgisayarın ekranını açar"},
        {"command": "kapat", "description": "Bilgisayarı kapatır"},
        {"command": "yenidenbaslat", "description": "Bilgisayarı yeniden başlatır"},
        {"command": "durum", "description": "Botun çalışıp çalışmadığını kontrol eder"},
        {"command": "yardim", "description": "Yardım mesajını görüntüler"}
    ]
    try:
        response = requests.post(url, json={"commands": commands}, timeout=10)
        if response.status_code == 200:
            logging.info("Telegram bot commands set successfully.")
        else:
            logging.error(f"Failed to set bot commands: {response.text}")
    except Exception as e:
        logging.error(f"Error setting bot commands: {e}")

def start_command_listener(on_request_photo):
    if not config.TELEGRAM_BOT_TOKEN:
        logging.warning("Telegram Bot Token is not configured. Listener not started.")
        return
    
    prevent_sleep()
    set_bot_commands()
    t = threading.Thread(target=_listen_for_commands, args=(on_request_photo,), daemon=True)
    t.start()
