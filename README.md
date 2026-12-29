#  ERP-Guard AI: ISO/IEC 42001 Uyumlu Otonom Satınalma ve MRP Ajanı

**ERP-Guard AI**, kurumsal ERP (Uyumsoft mantığı) üretim ve stok verilerini Endüstri Mühendisliği **MRP (Malzeme İhtiyaç Planlaması)** yaklaşımıyla analiz eden, tedarikçi seçimini **Agentic AI (Gemini)** ile optimize eden ve tüm kararları **ISO/IEC 42001 (Yapay Zekâ Yönetim Sistemi)** ile **ISO/IEC 27001 (Bilgi Güvenliği)** yönetişim bariyerlerinden geçiren uçtan uca bir karar destek prototipidir.

---

##  Çözdüğü İş Problemi ve Stratejik Değer

Kurumsal yapılarda yapay zekâ ajanlarının (Agentic AI) ERP sistemlerine doğrudan bağlanmasındaki en büyük engel **halüsinasyon riski, kontrolsüz bütçe harcamaları ve denetlenemezliktir.**

Bu proje, yapay zekâyı başıboş bırakmak yerine kurumsal yönetişim çerçevesine oturtur:
1. **Deterministik MRP + Olasılıksal AI Ayrımı:** Matematiksel net malzeme ihtiyacı hesaplamaları (`Mevcut Stok`, `Emniyet Stoğu`, `Açık Üretim Emirleri`) halüsinasyonu önlemek amacıyla deterministik Python/SQL motoruyla yapılır; yapay zekâ yalnızca çok kriterli tedarikçi optimizasyonu ve gerekçelendirme aşamasında devreye girer.
2. **ISO 42001 & ISO 27001 Guardrails (Güvenlik Bariyerleri):**
   - **Finansal Yetki Sınırı:** 100.000 TL üzerindeki siparişler otonom olarak kesilmez, **Human-in-the-Loop (Döngüde İnsan Onayı)** statüsüne çekilir.
   - **Tedarikçi Risk Filtresi:** Kalite puanı < 80 olan veya ISO 27001 uyumu bulunmayan tedarikçiler otomatik olarak risk bayrağıyla durdurulur.
3. **Değiştirilemez Denetim İzi (Audit Trail):** Ajanın verdiği her karar, kullandığı veriler, gerekçesi ve risk durumu zaman damgasıyla `iso42001_audit_log.json` dosyasına mühürlenir.

---

##  Sistem Mimarisi

```text
[Uyumsoft Mock ERP (SQLite)] 
       │  (Stok Kartları, Üretim Emirleri, Tedarikçi Performans Verileri)
       ▼
[Deterministik MRP Motoru (erp_database.py)] 
       │  (Net Sipariş İhtiyacı & Termin Süresi Hesabı)
       ▼
[Agentic AI Karar Katmanı (ai_agent_guard.py - Gemini 3.5 Flash-Lite)] 
       │  (Structured Output ile Tedarikçi Seçimi & Yönetici Gerekçesi)
       ▼
[ISO 42001 & 27001 Yönetişim Bariyeri (Guardrails)]
       ├──► Risk Yok (<100.000 TL & ISO Uyumlu) ──► Otonom ERP Talebi
       └──► Risk Var (>100.000 TL veya Düşük Puan) ──► Human-in-the-Loop (Direktör Onayı)
       │
       ▼
[Streamlit Yönetici Kontrol Paneli (app.py)] + [JSON Audit Log]
```

---

##  Kullanılan Teknolojiler

* **Dil & Veri İşleme:** Python 3.10+, SQLite, Pandas, Pydantic (Yapılandırılmış Çıktı Doğrulama)
* **Yapay Zekâ & Ajan Mimarisi:** Google GenAI SDK (`gemini-3.5-flash-lite`)
* **Yönetişim & Güvenlik:** ISO/IEC 42001 Guardrails, ISO/IEC 27001 `.env` Gizli Anahtar Yönetimi, JSON Audit Trail
* **Arayüz (Dashboard):** Streamlit

---

##  Kurulum ve Çalıştırma

1. Repoyu bilgisayarınıza klonlayın:
   ```bash
   git clone https://github.com
   cd erp-guard-ai
   ```

2. Sanal ortamı oluşturun ve aktif edin:
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   ```

3. Gerekli kütüphaneleri yükleyin:
   ```bash
   pip install -r requirements.txt
   ```

4. Ana dizinde `.env` dosyası oluşturup Gemini API anahtarınızı ekleyin:
   ```env
   GEMINI_API_KEY="API_ANAHTARINIZ"
   ```

5. Yönetici Kontrol Panelini başlatın:
   ```bash
   streamlit run app.py
   ```
