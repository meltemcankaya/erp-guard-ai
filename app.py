import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime

from erp_database import init_erp_database, run_mrp_calculation
from ai_agent_guard import run_procurement_agent

# Sayfa Ayarları (Kurumsal Geniş Görünüm)
st.set_page_config(
    page_title="ERP-Guard AI | ISO 42001 Yönetişim Paneli",
    page_icon="🛡️",
    layout="wide"
)

# Üst Başlık ve Kurumsal Kimlik
st.title("🛡️ ERP-Guard AI: ISO 42001 Uyumlu Otonom Satınalma Ajanı")
st.markdown("**Uyumsoft ERP Simülasyonu • Endüstri Mühendisliği MRP Motoru • ISO 27001 & ISO 42001 Baş Denetçi Yönetişim Bariyerleri**")
st.divider()

# Yan Menü (Kontrol Merkezi)
with st.sidebar:
    st.header("⚙️ Sistem Kontrolleri")
    st.info("Bu prototip, ERP üretim verilerini analiz ederek otonom satınalma önerileri üretir ve ISO 42001 kurallarına göre denetler.")
    
    if st.button("🔄 1. ERP Veritabanını Sıfırla (MRP)", use_container_width=True):
        init_erp_database()
        st.session_state.pop("ai_kararlari", None)
        st.success("Uyumsoft ERP örnek verileri yenilendi!")

    if st.button("🤖 2. AI Satınalma Ajanını Çalıştır", type="primary", use_container_width=True):
        with st.spinner("Gemini AI tedarikçileri analiz ediyor ve ISO 42001 denetimi uygulanıyor..."):
            kararlar = run_procurement_agent()
            st.session_state["ai_kararlari"] = kararlar
        st.success("Analiz ve ISO 42001 denetimi tamamlandı!")

    st.divider()
    st.caption("Kurallar: >100.000 TL veya Kalite Puanı <80 olan işlemler İnsan Onayına (HITL) düşer.")

# Ana Ekran Sekmeleri
tab1, tab2, tab3 = st.tabs(["📊 1. Uyumsoft ERP & MRP Analizi", "🤖 2. AI Kararları & ISO 42001 Onay", "📜 3. ISO 42001 Denetim İzi (Audit Log)"])

# SEKME 1: ERP ve MRP Tablosu
with tab1:
    st.subheader("Açık Üretim Emirleri ve Net Malzeme İhtiyacı (MRP)")
    if not os.path.exists("uyumsoft_mock_erp.db"):
        init_erp_database()
        
    tum_stoklar, siparis_gerekenler = run_mrp_calculation()
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Toplam Stok Kartı", f"{len(tum_stoklar)} Kalem")
    col2.metric("Sipariş Gerektiren Kritik Kalem", f"{len(siparis_gerekenler)} Kalem", delta="Acil Aksiyon", delta_color="inverse")
    col3.metric("Yeterli Stok (Sipariş Yok)", f"{len(tum_stoklar) - len(siparis_gerekenler)} Kalem")
    
    st.dataframe(tum_stoklar, use_container_width=True, hide_index=True)

# SEKME 2: AI Kararları ve Human-in-the-Loop
with tab2:
    st.subheader("Yapay Zekâ Tedarikçi Seçimi ve Yönetişim Bariyerleri")
    
    if "ai_kararlari" not in st.session_state:
        st.warning("👈 Analizi başlatmak için sol menüden **'2. AI Satınalma Ajanını Çalıştır'** butonuna basın.")
    else:
        kararlar = st.session_state["ai_kararlari"]
        
        for idx, k in enumerate(kararlar):
            with st.container(border=True):
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.markdown(f"### 📦 {k['stok_kodu']} — Seçilen: **{k['secilen_tedarikci_adi']}** (`{k['secilen_tedarikci_kodu']}`)")
                    st.write(f"**Sipariş Miktarı:** {k['siparis_miktari']:,.0f} Birim | **Birim Fiyat:** {k['birim_fiyat_tl']:,.2f} TL | **Toplam Tutar:** **{k['toplam_tutar_tl']:,.2f} TL**")
                    st.info(f"🧠 **Endüstri Müh. & AI Gerekçesi:** {k['secim_gerekcesi']}")
                
                with c2:
                    if "OTONOM" in k["yonetisim_durumu"]:
                        st.success(f"✅ {k['yonetisim_durumu']}")
                        st.caption(k["erp_aksiyonu"])
                    else:
                        st.error(f"🛑 {k['yonetisim_durumu']}")
                        for uyari in k["risk_uyarilari"]:
                            st.warning(f"⚠️ {uyari}")
                        
                        # İnsan Onayı (HITL) Butonları
                        btn1, btn2 = st.columns(2)
                        if btn1.button("✅ Onayla", key=f"onay_{idx}", use_container_width=True):
                            st.toast(f"{k['stok_kodu']} siparişi Direktör onayıyla Uyumsoft ERP'ye aktarıldı!", icon="✅")
                            k["yonetisim_durumu"] = "DİREKTÖR TARAFINDAN ONAYLANDI (HITL)"
                            st.rerun()
                        if btn2.button("❌ Reddet", key=f"red_{idx}", use_container_width=True):
                            st.toast(f"{k['stok_kodu']} siparişi reddedildi ve loglandı.", icon="🛑")
                            k["yonetisim_durumu"] = "DİREKTÖR TARAFINDAN REDDEDİLDİ"
                            st.rerun()

# SEKME 3: ISO 42001 Denetim İzi
with tab3:
    st.subheader("ISO/IEC 42001 Yapay Zekâ Yönetim Sistemi Denetim Kayıtları")
    if os.path.exists("iso42001_audit_log.json"):
        with open("iso42001_audit_log.json", "r", encoding="utf-8") as f:
            satirlar = [json.loads(line) for line in f if line.strip()]
        
        st.write(f"Toplam Kayıtlı Denetim İzi: **{len(satirlar)} Adet**")
        for kayit in reversed(satirlar):
            with st.expander(f"🕒 {kayit['zaman_damgasi']} | ID: {kayit['denetim_id']} | Stok: {kayit['karar_detayi']['stok_kodu']} ({kayit['karar_detayi']['yonetisim_durumu']})"):
                st.json(kayit)
    else:
        st.info("Henüz bir denetim kaydı oluşmadı.")
