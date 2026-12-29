import sqlite3
import pandas as pd

DB_NAME = "uyumsoft_mock_erp.db"

def init_erp_database():
    """Uyumsoft ERP mantığında Stok, Üretim Emirleri ve Tedarikçi tablolarını oluşturur."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Tabloları sıfırdan temiz kurmak için
    cursor.execute("DROP TABLE IF EXISTS stok_kartlari")
    cursor.execute("DROP TABLE IF EXISTS uretim_emirleri")
    cursor.execute("DROP TABLE IF EXISTS tedarikciler")

    # 1. Stok Kartları Tablosu
    cursor.execute("""
    CREATE TABLE stok_kartlari (
        stok_kodu TEXT PRIMARY KEY,
        stok_adi TEXT,
        birim TEXT,
        mevcut_stok REAL,
        emniyet_stogu REAL,
        standart_maliyet_tl REAL
    )
    """)

    # 2. Açık Üretim Emirleri (Reçete / BOM tüketimi)
    cursor.execute("""
    CREATE TABLE uretim_emirleri (
        is_emri_no TEXT PRIMARY KEY,
        stok_kodu TEXT,
        gerekli_miktar REAL,
        termin_gunu INTEGER
    )
    """)

    # 3. Onaylı Tedarikçi Listesi ve Performans Puanları
    cursor.execute("""
    CREATE TABLE tedarikciler (
        tedarikci_kodu TEXT PRIMARY KEY,
        tedarikci_adi TEXT,
        stok_kodu TEXT,
        birim_fiyat_tl REAL,
        teslim_suresi_gun INTEGER,
        kalite_puani INTEGER,
        iso_27001_uyumlu TEXT
    )
    """)

    # Örnek Gerçekçi Üretim Verileri Ekleme
    stok_verileri = [
        ("HM-101", "ST37 Sıcak Haddelenmiş Sac (2mm)", "KG", 1200, 1500, 32.50),
        ("HM-202", "Endüstriyel Servo Motor 1.5kW", "ADET", 18, 20, 8500.00),
        ("HM-303", "Paslanmaz Bağlantı Elemanı Seti", "KUTU", 450, 200, 420.00)
    ]
    cursor.executemany("INSERT INTO stok_kartlari VALUES (?, ?, ?, ?, ?, ?)", stok_verileri)

    uretim_verileri = [
        ("IE-2027-001", "HM-101", 2500, 7),   # Mevcut 1200, Emniyet 1500, İhtiyaç 2500 -> Net Eksik: 2800 KG
        ("IE-2027-002", "HM-202", 25, 10),    # Mevcut 18, Emniyet 20, İhtiyaç 25 -> Net Eksik: 27 ADET
        ("IE-2027-003", "HM-303", 150, 5)     # Mevcut 450, Emniyet 200, İhtiyaç 150 -> Yeterli Stok (Sipariş gerekmez)
    ]
    cursor.executemany("INSERT INTO uretim_emirleri VALUES (?, ?, ?, ?)", uretim_verileri)

    tedarikci_verileri = [
        ("TED-01", "Marmara Metal A.Ş.", "HM-101", 31.80, 4, 94, "Evet"),
        ("TED-02", "Anadolu Çelik Ltd.", "HM-101", 29.50, 9, 76, "Hayır"), # Ucuz ama geç teslim ve kalite puanı düşük!
        ("TED-03", "Otomasyon Dünyası A.Ş.", "HM-202", 8650.00, 5, 96, "Evet"),
        ("TED-04", "Global Motor İthalat", "HM-202", 8100.00, 14, 88, "Evet"), # Ucuz ama termin süresini (10 gün) aşıyor!
        ("TED-05", "Teknik Hırdavat A.Ş.", "HM-303", 415.00, 3, 92, "Evet")
    ]
    cursor.executemany("INSERT INTO tedarikciler VALUES (?, ?, ?, ?, ?, ?, ?)", tedarikci_verileri)

    conn.commit()
    conn.close()
    print("✅ Uyumsoft Mock ERP Veritabanı başarıyla oluşturuldu!")

def run_mrp_calculation():
    """Endüstri Mühendisliği MRP Mantığı: Net Malzeme İhtiyacını Hesaplar."""
    conn = sqlite3.connect(DB_NAME)
    query = """
    SELECT 
        s.stok_kodu,
        s.stok_adi,
        s.birim,
        s.mevcut_stok,
        s.emniyet_stogu,
        COALESCE(u.gerekli_miktar, 0) AS uretim_ihtiyaci,
        COALESCE(u.termin_gunu, 0) AS termin_gunu,
        (COALESCE(u.gerekli_miktar, 0) + s.emniyet_stogu - s.mevcut_stok) AS net_siparis_ihtiyaci
    FROM stok_kartlari s
    LEFT JOIN uretim_emirleri u ON s.stok_kodu = u.stok_kodu
    """
    df_mrp = pd.read_sql_query(query, conn)
    conn.close()
    
    # Sadece net ihtiyacı 0'dan büyük olan (sipariş gerektiren) kalemleri filtrele
    df_ihtiyac = df_mrp[df_mrp["net_siparis_ihtiyaci"] > 0].copy()
    return df_mrp, df_ihtiyac

def get_suppliers_for_item(stok_kodu):
    """İlgili stok kodu için onaylı tedarikçileri getirir."""
    conn = sqlite3.connect(DB_NAME)
    df_sup = pd.read_sql_query(
        "SELECT * FROM tedarikciler WHERE stok_kodu = ?", 
        conn, 
        params=(stok_kodu,)
    )
    conn.close()
    return df_sup

if __name__ == "__main__":
    init_erp_database()
    tum_stoklar, siparis_gerekenler = run_mrp_calculation()
    print("\n--- MRP NET İHTİYAÇ ANALİZİ ---")
    print(siparis_gerekenler[["stok_kodu", "stok_adi", "net_siparis_ihtiyaci", "termin_gunu"]])
