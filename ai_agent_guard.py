import os
import json
from datetime import datetime
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from erp_database import run_mrp_calculation, get_suppliers_for_item

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

class SatinAlmaOnerisi(BaseModel):
    stok_kodu: str = Field(description="Analiz edilen hammaddenin stok kodu")
    secilen_tedarikci_kodu: str = Field(description="Seçilen tedarikçinin kodu (örn: TED-01)")
    secilen_tedarikci_adi: str = Field(description="Seçilen tedarikçinin ticari unvanı")
    siparis_miktari: float = Field(description="MRP net sipariş ihtiyacı miktarı")
    birim_fiyat_tl: float = Field(description="Seçilen tedarikçinin birim fiyatı")
    toplam_tutar_tl: float = Field(description="Sipariş miktarı x birim fiyat")
    secim_gerekcesi: str = Field(description="Termin süresi, kalite puanı ve fiyat dengesini açıklayan yönetici özeti")

def iso_42001_guardrails(ai_karari: dict, tedarikci_detay: dict) -> dict:
    """ISO 27001 & ISO 42001 Baş Denetçi Kural Motoru"""
    risk_bayraklari = []
    
    if ai_karari["toplam_tutar_tl"] > 100000:
        risk_bayraklari.append(f"Bütçe Limiti Aşıldı ({ai_karari['toplam_tutar_tl']:,.2f} TL > 100.000 TL)")
        
    if tedarikci_detay["kalite_puani"] < 80:
        risk_bayraklari.append(f"Düşük Kalite Puanı ({tedarikci_detay['kalite_puani']} < 80)")
    if tedarikci_detay["iso_27001_uyumlu"] != "Evet":
        risk_bayraklari.append("Tedarikçi ISO 27001 Uyumlu Değil")

    if len(risk_bayraklari) > 0:
        ai_karari["yonetisim_durumu"] = "BEKLEMEDE - İNSAN ONAYI GEREKLİ (HITL)"
        ai_karari["risk_uyarilari"] = risk_bayraklari
        ai_karari["erp_aksiyonu"] = "Uyumsoft ERP'de taslak olarak bekletiliyor; Direktör onayı bekleniyor."
    else:
        ai_karari["yonetisim_durumu"] = "OTONOM ONAYLANDI"
        ai_karari["risk_uyarilari"] = ["Risk tespit edilmedi - Tüm ISO 42001/27001 kontrollerinden geçti."]
        ai_karari["erp_aksiyonu"] = "Uyumsoft ERP Satınalma Talebi otomatik oluşturuldu."

    audit_entry = {
        "denetim_id": f"AUD-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
        "zaman_damgasi": datetime.now().isoformat(),
        "ai_modeli": "gemini-3.5-flash-lite",
        "karar_detayi": ai_karari
    }
    
    with open("iso42001_audit_log.json", "a", encoding="utf-8") as f:
        f.write(json.dumps(audit_entry, ensure_ascii=False) + "\n")
        
    return ai_karari

def run_procurement_agent():
    """MRP ihtiyaçlarını okur, Gemini ajanına analiz ettirir ve ISO 42001 denetiminden geçirir."""
    _, siparis_gerekenler = run_mrp_calculation()
    tum_kararlar = []

    print("🤖 ERP-Guard AI Ajanı başlatılıyor...\n")

    for _, satir in siparis_gerekenler.iterrows():
        stok_kodu = satir["stok_kodu"]
        tedarikciler_df = get_suppliers_for_item(stok_kodu)
        tedarikciler_listesi = tedarikciler_df.to_dict(orient="records")

        prompt = f"""
        Sen kıdemli bir Endüstri Mühendisi ve ERP Satınalma Optimizasyon Ajanısın.
        Aşağıdaki MRP malzeme ihtiyacını ve onaylı tedarikçileri analiz et.
        
        KRİTİK KURALLAR:
        1. Üretim duruşu yaşanmaması için tedarikçinin 'teslim_suresi_gun' değeri, üretimin 'termin_gunu' değerinden KÜÇÜK veya EŞİT olmalıdır.
        2. Fiyat, kalite puanı ve ISO 27001 uyumunu birlikte değerlendirerek en optimum tedarikçiyi seç.
        3. Seçim gerekçeni bir yöneticiye sunar gibi net ve profesyonel bir dille açıkla.

        MRP İhtiyaç Bilgisi:
        {json.dumps(satir.to_dict(), ensure_ascii=False)}

        Alternatif Tedarikçiler:
        {json.dumps(tedarikciler_listesi, ensure_ascii=False)}
        """

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=SatinAlmaOnerisi,
                temperature=0.1
            ),
        )

        karar_dict = json.loads(response.text)
        
        secilen_ted = next(
            t for t in tedarikciler_listesi if t["tedarikci_kodu"] == karar_dict["secilen_tedarikci_kodu"]
        )
        denetlenmis_karar = iso_42001_guardrails(karar_dict, secilen_ted)
        tum_kararlar.append(denetlenmis_karar)

    return tum_kararlar

if __name__ == "__main__":
    sonuclar = run_procurement_agent()
    for s in sonuclar:
        print("=" * 60)
        print(f"📦 Stok Kodu      : {s['stok_kodu']}")
        print(f"🏭 Seçilen Firma  : {s['secilen_tedarikci_adi']} ({s['secilen_tedarikci_kodu']})")
        print(f"💰 Toplam Tutar   : {s['toplam_tutar_tl']:,.2f} TL")
        print(f"🛡️ ISO 42001 Durum: {s['yonetisim_durumu']}")
        print(f"⚠️ Uyarılar       : {', '.join(s['risk_uyarilari'])}")
        print(f"📝 AI Gerekçesi   : {s['secim_gerekcesi']}")
    print("=" * 60)
    print("\n✅ Tüm kararlar 'iso42001_audit_log.json' dosyasına mühürlendi.")
