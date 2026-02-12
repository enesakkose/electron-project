# 🚀 AI-Powered Expo Developer Assistant

Bu proje, Expo projelerinizi geliştirmeyi kolaylaştıran, ekran görüntüleri ve canlı DOM içeriği üzerinden bağlam (context) kurabilen akıllı bir Electron asistanıdır.

## 🏗️ Mimari

Proje iki ana bölümden oluşur:

1. **Frontend (electron-app)**: React + Vite + Electron ile geliştirilmiş arayüz.
2. **Backend (backend)**: FastAPI + OpenAI Assistant API + Anthropic Claude SDK ile güçlendirilmiş zeka katmanı.

---

## 🛠️ Kurulum

### 1. Dosyaları Hazırlayın

Projeyi klonladıktan sonra backend dizininde çevre değişkenlerini ayarlayın:

```bash
cd backend
cp .env.example .env
```

`.env` dosyasını açın ve şu anahtarları doldurun:

- `OPENAI_API_KEY`: OpenAI API anahtarınız.
- `OPENAI_ASSISTANT_ID`: Panelinize tanımlı asistan ID.
- `ANTHROPIC_API_KEY`: Claude API anahtarınız.
- `PROJECT_PATH`: Geliştirmek istediğiniz Expo projesinin tam yolu (full path).

### 2. Backend Kurulumu

```bash
python -m venv venv
source venv/bin/activate # Windows için: venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

### 3. Frontend Kurulumu

```bash
cd electron-app
npm install
npm run dev
```

---

## 🔥 Temel Özellikler

### 🧠 Gelişmiş Bağlam Tespiti (Advanced Auto-Detection)

Sistem, ekranda o an ne olduğunu anlamak için üç farklı sinyali birleştirir:

- **Live DOM Context**: Önizleme ekranındaki metinleri satır satır okur.
- **Component Scanning**: Hem `components/screens` hem de `components/ui` klasörlerini tarayarak, kullanılan bileşenler üzerinden hangi sayfada olduğunuzu nokta atışı bulur.
- **Weighted Scoring**: Kelime eşleşmeleri ve bileşen hiyerarşisine göre puanlama yaparak AI'yı en doğru dosyaya yönlendirir.

### 📸 Ekran Görüntüsü Desteği

Arayüz üzerinden screenshot eklemek için:

- **📎 Butonu**: Dosya seçiciyi açar.
- **Ctrl+V / ⌘+V**: Clipboard'dan resim yapıştırır.
- **Drag & Drop**: Masaüstünden herhangi bir resmi chat alanına sürükleyip bırakabilirsiniz.

### 🧵 Konuşma Hafızası (Thread Persistence)

OpenAI Assistant Thread entegrasyonu sayesinde sistem önceki mesajlarınızı, verdiğiniz özel talimatları ve üzerinde çalıştığınız değişiklikleri hiçbir zaman unutmaz.

### 🛡️ Risk Analizi ve Onay Sistemi

Tehlikeli olabilecek işlemler (dosya silme, toplu değişiklik vb.) öncesinde sistem sizi uyarır ve onay mekanizması üzerinden ilerler.

---

## 🎨 Tasarım Prensipleri

- **Cam Görünümü (Glassmorphism)**: Modern ve premium UI.
- **Responsive Simulator**: Küçük ekranlara uyum sağlayan akıllı emülatör skalası.
- **Akıllı Isınma (Smart Warming)**: Uygulama açıldığında projenizdeki tüm yapıyı (ekranlar, bileşenler, rotalar) otomatik tarayarak hazır hale gelir.
