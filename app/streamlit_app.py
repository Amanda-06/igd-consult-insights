import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import charts, config, etl, filters, kpi
from src.narasi import durasi, idn, jenis_kelamin

st.set_page_config(page_title="Konsultasi IGD", layout="wide")


def muat():
    try:
        return (*etl.load_processed(), False)
    except FileNotFoundError:
        return (*etl.load_processed(sample=True), True)


def grafik(fig, nama, judul, info=""):
    st.markdown(f"### {judul}")
    if not fig.data:
        st.info(charts.judul_teks(fig))
        return
    if info:
        st.caption(info)
    # Judul mengikuti lebar halaman. Sisakan ruang untuk judul panel.
    fig.layout.title = None
    if nama in {"jam", "hari", "umur", "usia", "jumlah"}:
        fig.layout.annotations = ()
    fig.update_layout(height=380, margin_t=52, font_size=13)
    if nama == "lama":
        for a, label in zip(fig.layout.annotations, ["Median", "> 24 jam"]):
            a.text = label
    st.plotly_chart(fig, theme=None, key=nama, config={
        "displaylogo": False, "modeBarButtons": [["toImage"]],
        "toImageButtonOptions": {"filename": nama, "scale": 3},
    })


def spesialis(data):
    r = kpi.spesialisasi_ranking(data)
    r = r[r.konsultasi > 0]
    if r.empty:
        st.info("Tidak ada konsultasi spesialis pada pilihan ini.")
        return
    semua = st.checkbox("Tampilkan semua spesialis") if len(r) > 8 else True
    top = r if semua else r.head(8)
    total = idn(r.konsultasi.sum(), 0)
    st.caption(f"Persentase dari {total} konsultasi spesialis · "
               f"{len(top)} dari {len(r)} bidang")
    fig = go.Figure(go.Bar(
        y=top.spesialisasi, x=top.konsultasi, orientation="h",
        text=[f"{idn(p)}%" for p in top.pct],
        textposition="outside", cliponaxis=False,
        marker_color=["#077582" if n == r.konsultasi.max() else "#6D8B97"
                      for n in top.konsultasi],
        hovertemplate="%{y}<br>%{x} konsultasi · %{text}<extra></extra>",
    ))
    fig.update_yaxes(autorange="reversed", automargin=True)
    fig.update_xaxes(visible=False, rangemode="tozero")
    fig.update_layout(height=80 + 38 * len(top), margin=dict(t=25, b=10, l=5, r=68),
                      separators=",.", bargap=0.35)
    st.plotly_chart(fig, key="spesialis", config={"displaylogo": False})


try:
    c, v, sampel = muat()
except FileNotFoundError:
    st.error("Data belum tersedia. Jalankan notebook 03_etl.ipynb.")
    st.stop()

awal, akhir = v.tanggal.min().date(), v.tanggal.max().date()
opsi = sorted(c.loc[c.peran_konsultan == "Spesialis", "spesialisasi"].dropna().unique())
with st.sidebar:
    st.header("Filter kunjungan")
    periode = st.date_input("Periode", (awal, akhir), awal, akhir)
    layanan = st.multiselect("Layanan", sorted(v.layanan.unique()))
    sex = st.multiselect("Jenis kelamin", ["L", "P"],
                         format_func={"L": "Laki-laki", "P": "Perempuan"}.get)
    usia = st.multiselect("Usia (tahun)", config.USIA_LABELS)
    pilihan = st.multiselect("Melibatkan spesialis", opsi)
    st.caption("Filter periode memakai tanggal masuk. Kosongkan pilihan untuk mencakup semua.")

rentang = (periode[0], periode[-1]) if periode else (awal, akhir)
data, kunj = filters.terapkan(c, v, rentang, layanan, sex, usia, pilihan)
st.title("Konsultasi telepon ke spesialis di IGD")
st.caption(f"SIMRS RSUD dr. Doris Sylvanus · {rentang[0]:%d/%m/%Y} – {rentang[1]:%d/%m/%Y}")
if sampel:
    st.warning("Menggunakan data sampel.")
if kunj.empty:
    st.warning("Tidak ada kunjungan. Coba perluas filter.")
    st.stop()

sp, kunj = etl.data_spesialis(data, kunj)
lama = kunj.los_jam.dropna()
panjang = int((lama > 24).sum())
hari = (rentang[1] - rentang[0]).days + 1
# Filter kunjungan memakai tanggal masuk. KPI harian juga memeriksa tanggal tindakan.
harian = "—"
catatan_hari = "Tanggal tindakan belum tersedia. Jalankan ulang ETL."
if "tanggal_tindakan_valid" in sp:
    dalam_periode = sp.tanggal_tindakan_valid.dropna().between(
        rentang[0].isoformat(), rentang[1].isoformat())
    jumlah_harian = int(dalam_periode.sum())
    harian = idn(jumlah_harian / hari)
    catatan_hari = f"{idn(jumlah_harian, 0)} bertanggal valid dalam {hari} hari"

kartu = [
    ("Kunjungan IGD", idn(len(kunj), 0), "Kunjungan dalam laporan"),
    ("Konsultasi spesialis", idn(len(sp), 0), "Catatan setelah pengulangan disisihkan"),
    ("Konsultasi per hari", harian, catatan_hari),
    ("Lama di IGD", durasi(lama.median()) if len(lama) else "—", "Waktu tengah dari masuk sampai keluar"),
    ("Lebih dari 24 jam", f"{idn(100 * panjang / len(lama))}%" if len(lama) else "—",
     f"{panjang} dari {len(lama)} kunjungan dengan durasi valid"),
]
st.html("""
<style>
.igd-ringkas{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(165px,100%),1fr));gap:.8rem}
.igd-kartu{background:white;color:#10303c;border:1px solid #c5dce0;border-top:4px solid #077582;
border-radius:.8rem;padding:1rem;display:flex;flex-direction:column;gap:.4rem}
.igd-kartu:last-child{border-top-color:#b45c26}
.igd-kartu strong{font-size:clamp(1.45rem,2.1vw,2rem);line-height:1.16}
.igd-kartu small{color:#415d68}
</style>
<div class="igd-ringkas">""" + "".join(
    f'<div class="igd-kartu"><span>{label}</span><strong>{angka}</strong><small>{arti}</small></div>'
    for label, angka, arti in kartu) + "</div>")

st.divider()
st.header("Spesialis yang paling sering dihubungi")
spesialis(sp)

st.divider()
st.header("Berapa konsultasi spesialis dalam satu kunjungan?")
st.write(f"{int(kunj.n_konsultasi.ge(3).sum())} dari {len(kunj)} kunjungan memiliki tiga catatan konsultasi spesialis atau lebih.")
grafik(charts.distribusi_konsultasi(kunj), "jumlah", "Konsultasi spesialis dalam satu kunjungan",
       "Angka nol berarti tidak ada spesialis yang teridentifikasi.")

st.divider()
st.header("Siapa pasiennya?")
st.write(jenis_kelamin(kunj))
kiri, kanan = st.columns(2)
with kiri:
    grafik(charts.histogram_usia(kunj), "umur", "Usia saat datang", "Hijau menandai usia 40 tahun ke atas.")
with kanan:
    grafik(charts.konsultasi_per_usia(kunj), "usia", "Konsultasi spesialis menurut usia",
           f"Garis putus-putus menunjukkan rata-rata {idn(kunj.n_konsultasi.mean(), 2)} per kunjungan.")

st.subheader("Rata-rata konsultasi spesialis per kunjungan menurut jenis kelamin")
menurut_sex = kunj.groupby("sex")["n_konsultasi"].agg(["mean", "size"]).reindex(["L", "P"]).dropna()
if menurut_sex.empty:
    st.info("Jenis kelamin belum tercatat untuk kunjungan terpilih.")
else:
    nama_kelompok = {"L": "Laki-laki", "P": "Perempuan"}
    label = [f"{nama_kelompok[kode]}<br>{int(baris['size'])} kunjungan"
             for kode, baris in menurut_sex.iterrows()]
    rata = menurut_sex["mean"]
    fig = go.Figure(go.Bar(
        x=rata, y=label, orientation="h", marker_color="#077582",
        text=[idn(nilai, 2) for nilai in rata], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}<br>%{text} konsultasi per kunjungan<extra></extra>",
    ))
    fig.update_xaxes(title_text="Konsultasi per kunjungan", range=[0, max(1, rata.max() * 1.25)])
    fig.update_yaxes(autorange="reversed", automargin=True)
    fig.update_layout(height=110 + 48 * len(rata), margin=dict(l=5, r=25, t=10, b=45),
                      bargap=0.45, separators=",.")
    st.plotly_chart(fig, key="konsultasi_jenis_kelamin", config={"displaylogo": False})
    if len(rata) == 2:
        selisih = abs(rata["L"] - rata["P"])
        st.caption(f"Selisih rata-rata pada data terpilih sebesar {idn(selisih, 2)} konsultasi per kunjungan.")

st.divider()
st.header("Kapan pasien datang ke IGD?")
puncak = kunj.jam_masuk.value_counts()
jam = ", ".join(f"{int(h):02d}.00" for h in sorted(puncak[puncak == puncak.max()].index))
st.write(f"Jam masuk tersibuk pada periode ini adalah {jam} ({puncak.max()} kunjungan pada masing-masing jam puncak).")
grafik(charts.tren_harian(kunj), "hari", "Kunjungan per tanggal", "Garis menunjukkan rata-rata bergerak 7 hari.")
grafik(charts.heatmap_hari_jam(kunj), "jam", "Pola kedatangan menurut hari dan jam",
       "Warna lebih gelap berarti lebih banyak kunjungan.")

st.divider()
st.header("Berapa lama pasien berada di IGD?")
per_layanan = kunj.groupby("layanan")["los_jam"].median().dropna()
if not per_layanan.empty:
    st.write("Waktu tengah dari masuk sampai keluar · " + " · ".join(
        f"{layanan} {durasi(jam)}" for layanan, jam in per_layanan.items()))
grafik(charts.lama_tinggal(kunj), "lama", "Lama kunjungan menurut layanan",
       "Median adalah waktu yang membagi kunjungan menjadi dua kelompok sama besar.")
grafik(charts.lama_per_waktu(kunj), "waktu", "Lama kunjungan menurut jam kedatangan",
       "Kelompok dengan kurang dari 5 kunjungan dikosongkan.")

st.divider()
st.header("Bagaimana data ini dihitung?")
with st.expander("Lihat perhitungan untuk filter aktif"):
    spes_asli = data.peran_konsultan.eq("Spesialis")
    st.write(f"Dari {len(data)} catatan tindakan, {int(spes_asli.sum())} mencantumkan spesialis. "
             f"Setelah {int(spes_asli.sum()) - len(sp)} pengulangan disisihkan, tersisa {len(sp)} catatan "
             f"pada {sp.kunjungan_id.nunique()} kunjungan. Dokter yang sama pada kunjungan dan tanggal "
             "yang sama dihitung sekali. Jumlah telepon sebenarnya tidak tercatat.")
    st.write(f"Di seluruh catatan terpilih terdapat {int(data.flag_duplikat_konsultasi.sum())} pengulangan, "
             f"{int(data.flag_konsultan_sama_reg.sum())} catatan dengan konsultan sama dengan dokter pendaftar, "
             f"dan {int(data.flag_konsultan_kosong.sum())} tanpa nama konsultan. Kategori bisa beririsan.")
    st.write(f"{len(kunj) - len(lama)} kunjungan dengan waktu keluar kosong atau durasi negatif "
             "disisihkan dari perhitungan lama kunjungan. Nomor SEP kosong tetap diperbolehkan "
             "karena pengelompokan menggunakan nomor kunjungan.")
    st.write("Kartu harian memakai tindakan pada kunjungan terpilih dengan tanggal tindakan dalam periode filter "
             "dan dalam rentang masuk–keluar yang valid. Penyebutnya seluruh hari kalender dalam periode. "
             "Peta jam memakai waktu kedatangan.")
with st.expander("Tindak lanjut"):
    st.write("Tinjau kunjungan yang melebihi 24 jam per layanan. Untuk memeriksa panggilan berulang, "
             "cocokkan waktu telepon dan identitas konsultan dengan catatan rumah sakit.")
with st.expander("Grafik pendukung · sesuai filter"):
    grafik(charts.sebaran_lama_tinggal(kunj), "sebaran", "Sebaran lama kunjungan")
    grafik(charts.dokter_registrasi(kunj), "dokter", "Dokter pendaftar")

st.caption("Amanda Arva Safaraya (2210817220022) · Visualisasi Data · Data dianonimkan")

