# 🔒 Akıllı Güvenlik Sistemi

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.x-green?style=for-the-badge&logo=opencv&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-API-cyan?style=for-the-badge&logo=telegram&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-orange?style=for-the-badge)

Bilgisayarınıza bağlı bir kamerayı (entegre web kamerası veya harici USB/IP kamera) izleyerek ortamdaki insan silüetlerini algılayan, CPU tasarruflu ve Telegram bildirim destekli akıllı güvenlik kamerası uygulaması.

---

## 📝 Çalışma Mantığı ve Çift Aşamalı Filtre

Yazılım, bilgisayarınızın işlemcisini yormamak ve rüzgar, ışık değişimi, kedi/köpek gibi etkenlerden kaynaklanan yanlış alarmları en aza indirmek için **Çift Aşamalı Güvenlik Filtresi** kullanır:

1. **Aşama 1 (Piksel Hareket Analizi):** Kamera görüntüsü çok düşük CPU kullanımıyla sürekli izlenir. Belirlediğiniz hareket eşiği aşılmadığı sürece yapay zeka modülü çalıştırılmaz.
2. **Aşama 2 (Yapay Zeka Destekli İnsan Tespiti):** Bir hareket algılandığında sistem derin öğrenme tabanlı insan algılama modülünü (HOG/SVM) çalıştırır. Eğer hareket eden nesne bir insan silüeti ise alarm tetiklenir.

**Alarm Tetiklendiğinde:** İnsan figürü kırmızı kutu içine alınır, üzerine `Insan Algilandi` etiketi basılır ve saniyeler içinde Telegram botunuz üzerinden telefonunuza anlık fotoğraf ve zaman damgası gönderilir.

---

## 🚀 Adım Adım Kurulum Kılavuzu

Sistemi kullanmaya başlamak için aşağıdaki adımları sırasıyla takip ediniz:

### 1. Telegram Botu Oluşturma (Token Alma)
1. Telegram uygulamasında **@BotFather** botunu aratın ve sohbete girip **Başlat** tuşuna basın.
2. Mesaj alanına `/newbot` yazın ve gönderin.
3. Botunuza görünecek bir isim verin (Örn: `Ev Kamera Botu`).
4. Botunuz için sonu mutlaka `_bot` ile biten bir kullanıcı adı tanımlayın (Örn: `benim_kamerali_guvenlik_bot`).
5. Bot oluşturulduğunda size verilen **API Token** değerini (Örn: `123456:ABC-def123...`) kopyalayın.

### 2. Alıcı Chat ID Değerinizi Bulma
1. BotFather'ın size verdiği bota ait tıklanabilir linke (Örn: `t.me/benim_kamerali_guvenlik_bot`) tıklayarak botunuzun sohbet penceresini açın.
2. Sohbet penceresinin altındaki **Başlat (Start)** butonuna basın. *Bu işlem botun size mesaj gönderebilmesi için zorunludur.*
3. Telegram arama kısmına **@userinfobot** yazın ve bu botu başlatın.
4. Karşınıza gelen mesajdaki sayısal **Id** değerini (Örn: `987654321`) kopyalayın.

### 3. Kontrol Paneli Yapılandırması
1. `Hazir_Paket` klasöründeki **Ayarlar.exe** dosyasını çalıştırın.
2. Kopyaladığınız **Telegram Bot Token** ve **Telegram Chat ID** bilgilerini ilgili alanlara yapıştırın.
3. Kameranızın dizin numarasını seçin (Dahili laptop kamerası için genellikle `0`, harici USB kamera için `1` veya `2`).
4. **Ayarları Kaydet** butonuna tıklayın.

### 4. Kamerayı Başlatma ve Test
1. Ayar panelindeki **Kamerayı Başlat** butonuna basın. Durum yazısı **Çalışıyor** olacaktır.
2. Kendi oluşturduğunuz Telegram botuna girip `/resim` komutunu yazıp gönderin.
3. Bot size anlık olarak oda görüntüsünü saat damgalı şekilde gönderiyorsa sisteminiz sorunsuz çalışıyor demektir.

---

## ⚙️ Kontrol Paneli Parametreleri

| Parametre Adı | Açıklama | Varsayılan Değer |
| :--- | :--- | :--- |
| **Telegram Bot Token** | Telegram API erişim anahtarı | *Zorunlu* |
| **Telegram Chat ID** | Fotoğrafların gönderileceği Telegram kullanıcı ID'niz | *Zorunlu* |
| **Kamera İndeksi** | Sistemin görüntüyü alacağı kamera ID'si | `0` |
| **Uyarı Bekleme Süresi** | İki alarm fotoğrafı arasındaki bekleme süresi (Saniye) | `60` |
| **İşleme FPS Değeri** | Saniyede analiz edilecek kare sayısı (Düşük olması CPU'yu yormaz) | `1.0` |
| **Aktif Çalışma Saatleri** | Sistemin koruma yapacağı saat aralığı (Örn: 22 - 8) | `0` - `24` |
| **Otomatik Başlat** | Bilgisayar açıldığında sistemin arka planda gizlice başlaması | `Pasif` |

---

## 📱 Telegram Komutları

* `/resim` : Güvenlik sisteminden o anki canlı görüntüyü talep eder. Canlı görüntü, üzerine yeşil renkli tarih ve saat damgası eklenerek gönderilir. *(Aktif çalışma saatleri dışında olsanız dahi bu komut her zaman çalışır).*

---

## 🔍 Sıkça Sorulan Sorular ve Sorun Giderme

#### Kamerayı başlatıyorum ama hemen duruyor veya hata veriyor?
* Windows Ayarları -> Gizlilik -> Kamera menüsünden uygulamaların kameranıza erişmesine izin verildiğinden emin olun.
* Kamera İndeksi değerini sırayla `1`, `2` yapıp kaydetmeyi deneyin.
* Ayrıntılı hata analizi için klasör içinde otomatik oluşan `app.log` dosyasını açıp inceleyebilirsiniz.

#### Telegram'dan `/resim` yazdığımda cevap gelmiyor?
* Botunuza ilk kez mesaj atıp **Başlat (Start)** butonuna bastığınızdan emin olun. Telegram politikaları gereği siz bota yazmadıkça bot size mesaj atamaz.
* Girdiğiniz Token veya Chat ID bilgilerinin doğruluğunu kontrol edin.

---

## ⚠️ Uygulamayı Tamamen Kaldırma

Uygulamayı tüm arka plan servisleri ve Windows başlangıç kayıtlarıyla birlikte bilgisayarınızdan temizlemek için:
1. `Ayarlar.exe` programını açın.
2. En altta bulunan kırmızı renkli **Uygulamayı Bilgisayardan Kaldır** butonuna tıklayın.
3. Kaldırma işlemi bittikten sonra klasörü tamamen silebilirsiniz.
