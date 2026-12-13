import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="COP31 Temiz Enerji", layout="wide")
st.title("☀️ COP31 Türkiye Temiz Enerji Dönüşümü Paneli")

# 1. Veri Okuma, Temizleme ve Dinamik Karbon Hesabı
@st.cache_data
def veriyi_hazirla():
    df = pd.read_csv("veri.csv").dropna()
    df["tarih_saat"] = pd.to_datetime(df["time"], format="%d:%m:%Y:%H:%M")
    df["saat"] = df["tarih_saat"].dt.hour
    df["yil"] = df["tarih_saat"].dt.year
    df["ay"] = df["tarih_saat"].dt.month

    def mevsim_bul(ay):
        if ay in [12, 1, 2]: return "Kış"
        elif ay in [3, 4, 5]: return "İlkbahar"
        elif ay in [6, 7, 8]: return "Yaz"
        else: return "Sonbahar"

    df["mevsim"] = df["ay"].apply(mevsim_bul)
    
    # Temiz enerji toplamı ve oranı
    df["temiz_enerji"] = df["solar"] + df["wind"] + df["hydro_dam"] + df["hydro_river"] + df["geothermal"] + df["biomass"]
    df["temiz_oran"] = (df["temiz_enerji"] / df["total_generation_MWh"]) * 100

    # Saatlik gerçek karbon yoğunluğu hesabı (gCO2 / kWh)
    komur_mwh = df["lignite"] + df["coal_imported"] + df["hard_coal"] + df["asphaltite_coal"]
    toplam_co2_kg = (
        komur_mwh * 950 +
        df["natural_gas"] * 490 +
        df["fuel_oil"] * 750 +
        df["geothermal"] * 38 +
        df["solar"] * 45 +
        (df["wind"] + df["hydro_dam"] + df["hydro_river"]) * 15
    )
    df["karbon_yogunlugu"] = toplam_co2_kg / df["total_generation_MWh"]
    return df

df = veriyi_hazirla()

# Sol Menü (Filtreler ve Rapor İndirme)
st.sidebar.header("🎛️ Veri Filtreleri")
secilen_yil = st.sidebar.selectbox("Yıl Seçin", ["Tüm Yıllar (2018-2023)", 2018, 2019, 2020, 2021, 2022, 2023])
secilen_mevsim = st.sidebar.selectbox("Mevsim Seçin", ["Tüm Mevsimler", "İlkbahar", "Yaz", "Sonbahar", "Kış"])

filtreli_df = df.copy()
if secilen_yil != "Tüm Yıllar (2018-2023)":
    filtreli_df = filtreli_df[filtreli_df["yil"] == secilen_yil]
if secilen_mevsim != "Tüm Mevsimler":
    filtreli_df = filtreli_df[filtreli_df["mevsim"] == secilen_mevsim]

# 2. En Temiz ve En Kirli Saati Bulma Kuralı
saatlik_ozet = filtreli_df.groupby("saat")[["temiz_oran", "karbon_yogunlugu"]].mean().reset_index()
en_temiz_satir = saatlik_ozet.loc[saatlik_ozet["temiz_oran"].idxmax()]
en_kirli_satir = saatlik_ozet.loc[saatlik_ozet["temiz_oran"].idxmin()]

en_temiz_saat = int(en_temiz_satir["saat"])
en_yuksek_oran = en_temiz_satir["temiz_oran"]
en_kirli_saat = int(en_kirli_satir["saat"])
en_dusuk_oran = en_kirli_satir["temiz_oran"]
ortalama_temiz = filtreli_df["temiz_oran"].mean()
ortalama_karbon = filtreli_df["karbon_yogunlugu"].mean()

# Üst Özet Kartları (KPI)
k_ust1, k_ust2, k_ust3, k_ust4 = st.columns(4)
k_ust1.metric("Ortalama Temiz Enerji", f"%{ortalama_temiz:.1f}", delta="COP31 Hedefi: %35")
k_ust2.metric("Ortalama Karbon Yoğunluğu", f"{ortalama_karbon:.0f} gCO₂/kWh")
k_ust3.metric("En Temiz Saat", f"{en_temiz_saat:02d}:00", delta=f"%{en_yuksek_oran:.1f} Temiz")
k_ust4.metric("En Yoğun Fosil Saati", f"{en_kirli_saat:02d}:00", delta=f"%{en_dusuk_oran:.1f} Temiz", delta_color="inverse")

# Sol menüye rapor indirme butonu ekleyelim
st.sidebar.divider()
st.sidebar.subheader("📥 Jüri / Yönetici Raporu")
csv_veri = saatlik_ozet.to_csv(index=False).encode("utf-8")
st.sidebar.download_button(
    label="Saatlik Analiz Tablosunu İndir (CSV)",
    data=csv_veri,
    file_name=f"cop31_analiz_{secilen_yil}_{secilen_mevsim}.csv",
    mime="text/csv"
)

# 3. Yan Yana 3 Grafik
col1, col2, col3 = st.columns(3)

with col1:
    fig1 = px.bar(
        saatlik_ozet,
        x="saat",
        y="temiz_oran",
        title="1. Saatlere Göre Temiz Enerji (%)",
        labels={"saat": "Saat", "temiz_oran": "Temiz Oran (%)"},
        color="temiz_oran",
        color_continuous_scale="Greens"
    )
    st.plotly_chart(fig1, width="stretch")

with col2:
    kaynaklar = pd.DataFrame({
        "Kaynak": ["Hidroelektrik", "Rüzgar", "Güneş", "Jeotermal", "Biyokütle"],
        "Ortalama_MWh": [
            (filtreli_df["hydro_dam"] + filtreli_df["hydro_river"]).mean(),
            filtreli_df["wind"].mean(),
            filtreli_df["solar"].mean(),
            filtreli_df["geothermal"].mean(),
            filtreli_df["biomass"].mean()
        ]
    })
    fig2 = px.pie(
        kaynaklar,
        values="Ortalama_MWh",
        names="Kaynak",
        title="2. Temiz Kaynak Dağılımı",
        hole=0.4
    )
    st.plotly_chart(fig2, width="stretch")

with col3:
    fig3 = px.line(
        saatlik_ozet,
        x="saat",
        y="karbon_yogunlugu",
        markers=True,
        title="3. Saatlik Gerçek Karbon Yoğunluğu (gCO₂/kWh)",
        labels={"saat": "Saat", "karbon_yogunlugu": "gCO₂ / kWh"}
    )
    fig3.update_traces(line_color="#FF4B4B", line_width=3)
    st.plotly_chart(fig3, width="stretch")

# 4. Etkileşimli Karar ve Simülasyon Sekmeleri
st.divider()
tab1, tab2, tab3, tab4 = st.tabs([
    "🏫 Okul Çatısı Güneş Paneli", 
    "🚀 COP31 2035 Gelecek Simülatörü", 
    "⚡ Akıllı Cihaz Zamanlayıcı",
    "🤖 Akıllı Eylem Planı"
])

with tab1:
    st.subheader("Okul Çatısı Güneş Paneli Tasarruf ve Fatura Hesaplayıcı")
    cati_alani = st.slider("Okul Çatısı Kullanılabilir Alanı (m²)", min_value=50, max_value=1000, value=300, step=25)
    kurulu_guc_kw = cati_alani * 0.2
    yillik_uretim_kwh = kurulu_guc_kw * 4.2 * 365
    onlenen_co2_ton = (yillik_uretim_kwh * (ortalama_karbon / 1000)) / 1000
    kurtarilan_agac = int(onlenen_co2_ton * 45)
    yillik_tasarruf_tl = yillik_uretim_kwh * 3.5

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Yıllık Temiz Elektrik", f"{yillik_uretim_kwh:,.0f} kWh")
    k2.metric("Yıllık Fatura Tasarrufu", f"{yillik_tasarruf_tl:,.0f} ₺")
    k3.metric("Önlenen Karbon Salımı", f"{onlenen_co2_ton:.2f} Ton CO₂")
    k4.metric("Kurtarılan Ağaç Eşdeğeri", f"{kurtarilan_agac} Ağaç / Yıl")

with tab2:
    st.subheader("COP31 2035 Yenilenebilir Kapasite Artış Simülatörü")
    s_col1, s_col2 = st.columns(2)
    gunes_artis = s_col1.slider("Güneş Enerjisi Kapasite Artışı (%)", 0, 200, 50, step=10)
    ruzgar_artis = s_col2.slider("Rüzgar Enerjisi Kapasite Artışı (%)", 0, 200, 50, step=10)

    yeni_gunes = filtreli_df["solar"] * (1 + gunes_artis / 100)
    yeni_ruzgar = filtreli_df["wind"] * (1 + ruzgar_artis / 100)
    yeni_temiz = yeni_gunes + yeni_ruzgar + filtreli_df["hydro_dam"] + filtreli_df["hydro_river"] + filtreli_df["geothermal"] + filtreli_df["biomass"]
    
    yeni_oran = (yeni_temiz.clip(upper=filtreli_df["total_generation_MWh"]) / filtreli_df["total_generation_MWh"]).mean() * 100
    fark = yeni_oran - ortalama_temiz

    m1, m2 = st.columns(2)
    m1.metric("Mevcut Temiz Enerji Oranı", f"%{ortalama_temiz:.1f}")
    m2.metric("Simülasyon Sonucu Yeni Oran", f"%{yeni_oran:.1f}", delta=f"+%{fark:.1f} Artış")

with tab3:
    st.subheader("Bireysel/Okul Cihazı Karbon Zamanlayıcı")
    c1, c2 = st.columns(2)
    cihaz = c1.selectbox("Cihaz veya Alan Seçin", [
        "Okul Bilgisayar Laboratuvarı (20 PC - 4 kW)",
        "3D Yazıcı Atölyesi (5 Yazıcı - 1.5 kW)",
        "Ev Tipi Çamaşır + Bulaşık Makinesi (2.2 kW)",
        "Elektrikli Araç Şarjı (7.4 kW)"
    ])
    kullanim_saati = c2.slider("Günde Kaç Saat Çalışıyor?", 1, 10, 3)

    guc_map = {
        "Okul Bilgisayar Laboratuvarı (20 PC - 4 kW)": 4.0,
        "3D Yazıcı Atölyesi (5 Yazıcı - 1.5 kW)": 1.5,
        "Ev Tipi Çamaşır + Bulaşık Makinesi (2.2 kW)": 2.2,
        "Elektrikli Araç Şarjı (7.4 kW)": 7.4
    }
    secilen_guc = guc_map[cihaz]
    yillik_kwh = secilen_guc * kullanim_saati * 365
    karbon_farki_kg = (en_kirli_satir["karbon_yogunlugu"] - en_temiz_satir["karbon_yogunlugu"]) / 1000
    kurtarilan_co2_kg = yillik_kwh * karbon_farki_kg

    st.success(f"💡 Bu cihazı saat **{en_kirli_saat:02d}:00** yerine **{en_temiz_saat:02d}:00** civarında çalıştırırsanız, yılda yaklaşık **{kurtarilan_co2_kg:.1f} kg CO₂** salımını sadece saat değiştirerek önleyebilirsiniz!")

with tab4:
    st.subheader("📋 Seçili Dönem İçin Otomatik Karar Özeti")
    st.write(f"**Analiz Dönemi:** {secilen_yil} - {secilen_mevsim}")
    st.markdown(f"""
    * **Şebeke Durumu:** Seçili dönemde elektrik üretiminin ortalama **%{ortalama_temiz:.1f}**'i yenilenebilir kaynaklardan sağlanırken, birim karbon yoğunluğu **{ortalama_karbon:.0f} gCO₂/kWh** seviyesinde gerçekleşmiştir.
    * **En Verimli Tüketim Penceresi:** Şebekenin en temiz olduğu **{en_temiz_saat:02d}:00** saatinde enerji yoğun işlemler (okul atölyeleri, şarj istasyonları, beyaz eşyalar) planlanmalıdır.
    * **Kritik Uyarı Saati:** Fosil yakıtların devreye girdiği **{en_kirli_saat:02d}:00** saatinde gereksiz yüklerin kısılması karbon salımını doğrudan düşürür.
    """)