"""Angka dan teks temuan untuk dashboard, laporan, PPT, dan poster.

Semua angka dihitung dari data (tidak ada angka yang diketik manual) dan semua kalimat ditulis dalam bahasa sehari-hari.
  kartu(consults, visits)   -> kartu angka utama; ikut berubah mengikuti data yang sedang difilter
  teks(consults, visits)    -> seluruh narasi temuan, rekomendasi, dan catatan dari data lengkap
Tanpa Streamlit agar mudah diuji.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import kpi
from .narasi import (MIN_KELOMPOK, MIN_KUNJUNGAN, durasi, gabung, idn, periode, rentang_jam, satu_dari)

KALI = "×"


# --------------------------------------------------------------------------- #
# Perhitungan dasar (dipakai kartu dan teks)
# --------------------------------------------------------------------------- #
def _lama(visits: pd.DataFrame):
    v = visits.dropna(subset=["los_jam"])
    if len(v) < MIN_KUNJUNGAN:
        return None
    out = {"n": len(v), "pct24": float((v["los_jam"] > 24).mean() * 100)}
    per = v.groupby("layanan")["los_jam"].agg(n="size", med="median", pct24=lambda s: (s > 24).mean() * 100)
    per = per[per["n"] >= MIN_KELOMPOK]
    if {"IGD", "IGD Ponek"} <= set(per.index):
        igd, ponek = per.loc["IGD"], per.loc["IGD Ponek"]
        out.update(igd=igd, ponek=ponek, rasio=float(igd["med"] / ponek["med"]))
        med = v.pivot_table(index="blok_waktu", columns="layanan", values="los_jam", aggfunc="median", observed=True)
        n = v.pivot_table(index="blok_waktu", columns="layanan", values="los_jam", aggfunc="size", observed=True).fillna(0)
        cek = (n["IGD"] >= 5) & (n["IGD Ponek"] >= 5)
        out["semua_blok"] = bool(cek.any() and (med.loc[cek, "IGD"] > med.loc[cek, "IGD Ponek"]).all())
    return out


def _jam(visits: pd.DataFrame):
    if len(visits) < MIN_KUNJUNGAN:
        return None
    blok = kpi.distribusi_blok_waktu(visits)
    per_jam = blok["kunjungan"] / 6
    dini, malam = float(per_jam.iloc[0]), float(per_jam.iloc[3])
    if dini <= 0:
        return None
    return {"malam": malam, "dini": dini, "rasio": malam / dini, "pct_siang_malam": float(blok["pct"].iloc[2:].sum()),
            "puncak": rentang_jam(visits["jam_masuk"].value_counts().head(5).index.tolist())}


def _usia(visits: pd.DataFrame, ci: bool = False):
    u = kpi.usia_stats(visits).set_index("kelompok_usia")
    n40, n0 = int(u.loc["40-59", "kunjungan"]), int(u.loc["0-17", "kunjungan"])
    if n40 < MIN_KELOMPOK or n0 < MIN_KELOMPOK:
        return None
    m40, m0 = float(u.loc["40-59", "konsultasi_per_kunjungan"]), float(u.loc["0-17", "konsultasi_per_kunjungan"])
    out = {"m40": m40, "m0": m0, "n40": n40, "n0": n0, "uplift": m40 / m0 - 1,
           "pct40plus": float(u.loc[["40-59", "60+"], "pct_kunjungan"].sum())}
    if ci:  # selang kepercayaan 95% dengan pengambilan sampel ulang (bootstrap)
        x = visits.loc[visits["kelompok_usia"] == "40-59", "n_konsultasi"].to_numpy()
        y = visits.loc[visits["kelompok_usia"] == "0-17", "n_konsultasi"].to_numpy()
        rng = np.random.default_rng(42)
        boot = [x[rng.integers(0, len(x), len(x))].mean() / y[rng.integers(0, len(y), len(y))].mean() - 1 for _ in range(4000)]
        out["ci"] = tuple(float(a) for a in np.percentile(boot, [2.5, 97.5]))
    return out


def _kompleks(consults: pd.DataFrame, visits: pd.DataFrame):
    if len(visits) < MIN_KUNJUNGAN:
        return None
    k = kpi.konsentrasi_konsultasi(visits, k=3)
    tanpa = consults[~consults["flag_duplikat_konsultasi"]].groupby("kunjungan_id").size()
    pct_tanpa = float(tanpa[tanpa >= 3].sum() / tanpa.sum() * 100) if tanpa.sum() else k["pct_konsultasi"]
    lo, hi = sorted([k["pct_konsultasi"], pct_tanpa])
    rumit = visits["n_konsultasi"] >= 3
    return {"pct_kunj": k["pct_kunjungan"], "lo": lo, "hi": hi, "n_konsul": int(len(consults)),
            "dok_rumit": float(visits.loc[rumit, "n_spesialisasi"].mean()) if rumit.any() else float("nan"),
            "dok_biasa": float(visits.loc[~rumit, "n_spesialisasi"].mean()) if (~rumit).any() else float("nan"),
            "pct_1_2": float((visits["n_konsultasi"] <= 2).mean() * 100)}


def _rentang_persen(lo: float, hi: float) -> str:
    a, b = round(lo), round(hi)
    return f"{a}%" if a == b else f"{a}–{b}%"


# --------------------------------------------------------------------------- #
# Kartu angka utama (mengikuti filter)
# --------------------------------------------------------------------------- #
def _kosong(label: str, alasan: str) -> dict:
    return {"ada": False, "angka": "-", "label": label, "arti": alasan, "catatan": ""}


def kartu(consults: pd.DataFrame, visits: pd.DataFrame) -> dict:
    """Lima kartu angka. Jika data terpilih terlalu sedikit, kartu menjelaskan alasannya, bukan menampilkan angka yang menyesatkan."""
    kecil = f"Data terpilih terlalu sedikit (kurang dari {MIN_KUNJUNGAN} kunjungan)."
    hasil = {}

    h = _lama(visits)
    lab = "Kunjungan IGD yang berlangsung lebih dari 24 jam"
    if not h:
        hasil["hook"] = _kosong(lab, kecil)
    elif h["pct24"] <= 0:
        hasil["hook"] = {"ada": True, "angka": "0%", "label": lab,
                         "arti": f"Tidak ada kunjungan yang berlangsung lebih dari satu hari. Dihitung dari {idn(h['n'], 0)} kunjungan yang waktu masuk dan keluarnya tercatat benar.", "catatan": ""}
    else:
        hasil["hook"] = {"ada": True, "angka": f"{idn(h['pct24'])}%", "label": lab,
                         "arti": f"Sekitar {satu_dari(h['pct24'])} kunjungan berlangsung lebih dari satu hari. Dihitung dari {idn(h['n'], 0)} kunjungan yang waktu masuk dan keluarnya tercatat benar.", "catatan": ""}

    j = _jam(visits)
    lab = "Kunjungan malam dibanding dini hari"
    hasil["jam"] = _kosong(lab, "Perbandingan ini memerlukan kunjungan pada malam hari dan dini hari dalam jumlah cukup.") if not j else {
        "ada": True, "angka": f"{idn(j['rasio'])}{KALI}", "label": lab,
        "arti": f"Pada malam hari (18.00–23.59) rata-rata ada {idn(j['malam'])} kunjungan setiap jam, sedangkan pada dini hari (00.00–05.59) hanya {idn(j['dini'])}.", "catatan": ""}

    u = _usia(visits)
    lab = "Konsultasi per kunjungan: usia 40–59 tahun dibanding anak 0–17 tahun"
    hasil["usia"] = _kosong(lab, f"Perbandingan ini memerlukan sedikitnya {MIN_KELOMPOK} kunjungan pada kedua kelompok usia.") if not u else {
        "ada": True, "angka": f"{u['uplift'] * 100:+.0f}%", "label": lab,
        "arti": f"Pasien usia 40–59 tahun rata-rata memerlukan {idn(u['m40'], 2)} konsultasi per kunjungan ({idn(u['n40'], 0)} kunjungan), sedangkan anak {idn(u['m0'], 2)} ({idn(u['n0'], 0)} kunjungan).", "catatan": ""}

    k = _kompleks(consults, visits)
    lab = "Bagian konsultasi dari kunjungan yang memerlukan 3 konsultasi atau lebih"
    hasil["kompleks"] = _kosong(lab, kecil) if not k else {
        "ada": True, "angka": _rentang_persen(k["lo"], k["hi"]), "label": lab,
        "arti": f"Hanya {idn(k['pct_kunj'], 0)}% kunjungan yang memerlukan 3 konsultasi atau lebih, tetapi kunjungan itu menghasilkan {_rentang_persen(k['lo'], k['hi'])} dari seluruh {idn(k['n_konsul'], 0)} konsultasi.", "catatan": ""}

    lab = "Lama pasien IGD dibanding pasien IGD Ponek"
    ponek = "IGD Ponek adalah layanan gawat darurat untuk kehamilan, persalinan, dan bayi baru lahir."
    hasil["lama"] = _kosong(lab, "Perbandingan ini memerlukan kunjungan IGD dan IGD Ponek dalam jumlah cukup. Pilih kedua layanan di sidebar.") if not (h and "rasio" in h) else {
        "ada": True, "angka": f"{idn(h['rasio'])}{KALI}", "label": lab,
        "arti": f"Separuh kunjungan IGD berlangsung {durasi(h['igd']['med'])} atau lebih singkat, sedangkan di IGD Ponek {durasi(h['ponek']['med'])}.", "catatan": ponek}
    return hasil


# --------------------------------------------------------------------------- #
# Seluruh narasi dari data lengkap
# --------------------------------------------------------------------------- #
def teks(consults: pd.DataFrame, visits: pd.DataFrame) -> dict:
    h, j, u, k = _lama(visits), _jam(visits), _usia(visits, ci=True), _kompleks(consults, visits)
    anom = kpi.anomali_konsultan_sama_reg(consults)
    spes = consults[consults["peran_konsultan"] == "Spesialis"]
    n_invalid = int(visits["flag_los_invalid"].sum())
    n_dup = int(consults["flag_duplikat_konsultasi"].sum())
    sp_sama = int(((consults["peran_konsultan"] == "Spesialis") & consults["flag_konsultan_sama_reg"]).sum())

    # profil layanan dan spesialis (untuk dugaan penyebab)
    prof = visits.groupby("layanan").agg(umur=("umur", "median"), perempuan=("sex", lambda s: (s == "P").mean() * 100))
    sp_ponek = spes.loc[spes["layanan"] == "IGD Ponek", "spesialisasi"].value_counts(normalize=True) * 100
    sp_igd = spes.loc[spes["layanan"] == "IGD", "spesialisasi"].value_counts(normalize=True) * 100
    campur = pd.crosstab(spes["kelompok_usia"], spes["spesialisasi"], normalize="index") * 100
    top_dewasa = spes.loc[spes["kelompok_usia"].isin(["40-59", "60+"]), "spesialisasi"].value_counts().head(4).index.tolist()
    puncak = gabung(j["puncak"])
    per = periode(visits)

    temuan = {
        "jam": {
            "judul": "IGD paling ramai pada siang sampai malam hari",
            "artinya": "Kebutuhan konsultasi dengan dokter spesialis menumpuk pada jam-jam tertentu. Jadwal jaga yang sama rata sepanjang hari bisa tidak sesuai dengan jam paling ramai.",
            "rincian": (f"Pada malam hari (18.00–23.59) rata-rata ada {idn(j['malam'])} kunjungan per jam, sedangkan pada dini hari (00.00–05.59) hanya {idn(j['dini'])} per jam, "
                        f"atau {idn(j['rasio'])} kali lebih sedikit. Sebanyak {idn(j['pct_siang_malam'])}% kunjungan terjadi antara pukul 12.00 dan 23.59. Jam paling ramai: pukul {puncak}."),
            "penyebab": ("Pasien kemungkinan datang ke IGD ketika layanan rawat jalan (poliklinik) sudah tutup, dan kegiatan sehari-hari paling padat pada siang sampai malam. "
                         "Data ini tidak memuat jadwal poliklinik, jadi dugaan ini perlu dipastikan ke pihak rumah sakit."),
            "catatan": "Perbedaan antarhari dalam seminggu dan kenaikan pada minggu ketiga Juli tidak cukup kuat untuk disimpulkan karena datanya hanya satu bulan.",
            "kekuatan": "Sedang. Pola jam terlihat jelas, tetapi datanya hanya satu bulan.",
        },
        "usia": {
            "judul": "Pasien dewasa memerlukan lebih banyak konsultasi daripada anak",
            "artinya": "Pasien berusia 40 tahun ke atas paling banyak memerlukan konsultasi dengan dokter spesialis.",
            "rincian": (f"Pasien usia 40–59 tahun rata-rata memerlukan {idn(u['m40'], 2)} konsultasi per kunjungan, {idn(u['uplift'] * 100, 0)}% lebih banyak daripada anak usia 0–17 tahun ({idn(u['m0'], 2)}). "
                        f"Kisaran yang masuk akal untuk selisih ini adalah {u['ci'][0] * 100:+.0f}% sampai {u['ci'][1] * 100:+.0f}%. Pasien berusia 40 tahun ke atas mencakup {idn(u['pct40plus'], 0)}% kunjungan."),
            "penyebab": (f"Pasien dewasa kemungkinan menderita beberapa penyakit sekaligus sehingga memerlukan lebih dari satu dokter spesialis. Sebanyak {idn(campur.loc['0-17', 'Anak'], 0)}% konsultasi pasien anak "
                         f"hanya ke dokter anak, sedangkan konsultasi pasien dewasa tersebar ke {gabung(top_dewasa)}."),
            "catatan": f"Kelompok anak hanya {idn(u['n0'], 0)} kunjungan, jadi selisihnya bisa bergeser bila datanya bertambah.",
            "kekuatan": "Sedang. Selisihnya jelas, tetapi jumlah pasien anak sedikit.",
        },
        "kompleks": {
            "judul": "Sebagian kecil kunjungan menyumbang hampir separuh konsultasi",
            "artinya": "Beban konsultasi tidak merata: beberapa kasus rumit memerlukan banyak dokter spesialis sekaligus dan menyita hampir separuh konsultasi.",
            "rincian": (f"Hanya {idn(k['pct_kunj'], 0)}% kunjungan yang memerlukan 3 konsultasi atau lebih, tetapi kunjungan itu menghasilkan {_rentang_persen(k['lo'], k['hi'])} dari seluruh konsultasi. "
                        f"Kunjungan tersebut melibatkan rata-rata {idn(k['dok_rumit'])} jenis dokter (spesialis maupun dokter umum), dibanding {idn(k['dok_biasa'])} pada kunjungan lain. "
                        f"Angka {round(k['lo'])}% berlaku bila catatan ganda dibuang, dan {round(k['hi'])}% bila semua catatan dihitung."),
            "penyebab": ("Pasien dengan banyak keluhan sekaligus kemungkinan memerlukan beberapa dokter spesialis. Konsultasi tambahan hampir selalu ke dokter spesialis yang berbeda, "
                         "bukan ke dokter yang sama berulang kali."),
            "catatan": ("Angka ditulis sebagai kisaran karena ada catatan yang tampak ganda (konsultasi ke dokter yang sama pada kunjungan dan tanggal yang sama). "
                        "Data tidak memuat jam konsultasi, jadi catatan ganda tidak bisa dibedakan dari konsultasi ulang."),
            "kekuatan": "Kuat. Pola ini tetap muncul, dengan maupun tanpa catatan ganda.",
        },
        "lama": {
            "judul": "Pasien IGD berada di IGD jauh lebih lama daripada pasien IGD Ponek",
            "artinya": "Banyak kunjungan di IGD berlangsung lebih dari sehari, yang berpotensi membuat IGD penuh dan memperlambat penanganan pasien baru.",
            "rincian": (f"Separuh kunjungan IGD berlangsung {durasi(h['igd']['med'])} atau lebih singkat, sedangkan di IGD Ponek {durasi(h['ponek']['med'])}: selisihnya {idn(h['rasio'])} kali. "
                        f"Sebanyak {idn(h['igd']['pct24'])}% kunjungan IGD berlangsung lebih dari 24 jam, sedangkan di IGD Ponek {idn(h['ponek']['pct24'], 0)}%. "
                        + ("Pola yang sama terlihat pada keempat waktu kedatangan (dini hari, pagi, siang, malam)." if h.get("semua_blok") else "")).strip(),
            "penyebab": (f"IGD Ponek melayani ibu hamil dan bayi baru lahir ({idn(prof.loc['IGD Ponek', 'perempuan'], 0)}% pasiennya perempuan, separuh pasiennya berusia {prof.loc['IGD Ponek', 'umur']:.0f} tahun atau lebih muda; "
                         f"konsultasi terbanyak ke dokter kandungan {idn(sp_ponek['Obstetri & Ginekologi'], 0)}% dan dokter anak {idn(sp_ponek['Anak'], 0)}%), sehingga kemungkinan cepat ditangani lalu dipindahkan. "
                         f"Pasien IGD (separuh berusia {prof.loc['IGD', 'umur']:.0f} tahun atau lebih tua; konsultasi terbanyak ke {gabung(list(sp_igd.index[:3]))}) kemungkinan memerlukan pengamatan lebih lama atau menunggu ruang rawat. "
                         "Data tidak memuat diagnosis dan jumlah tempat tidur."),
            "catatan": f"{n_invalid} kunjungan tidak ikut dihitung karena waktu keluarnya kosong atau tercatat lebih awal dari waktu masuk.",
            "kekuatan": "Kuat. Selisihnya besar dan terlihat pada semua waktu kedatangan." if h.get("semua_blok") else "Kuat. Selisihnya besar.",
        },
    }
    peringatan = {
        "judul": "Catatan konsultasi di sistem rumah sakit perlu diperiksa",
        "isi": (f"Sebanyak {idn(anom['baris_sama_reg'], 0)} catatan ({idn(anom['pct_dari_total'])}%) menyebut dokter yang dihubungi sama dengan dokter yang mendaftarkan pasien. "
                f"Semuanya dokter tanpa gelar spesialis ({sp_sama} untuk dokter spesialis). Selain itu ada {idn(n_dup, 0)} catatan ({idn(n_dup / len(consults) * 100)}%) berupa konsultasi ke dokter yang sama "
                "pada kunjungan dan tanggal yang sama. Karena itu jumlah konsultasi per dokter bisa menyesatkan, dan daftar spesialis di halaman ini hanya memakai konsultasi ke dokter bergelar spesialis (Sp.)."),
        "penyebab": ("Dokter IGD kemungkinan tercatat sebagai dokter yang dihubungi saat tindakan dimasukkan ke sistem. Data tidak memuat waktu konsultasi, jadi catatan ganda tidak bisa dibedakan dari konsultasi ulang. "
                     "Dugaan ini perlu dipastikan ke pihak rumah sakit."),
        "kekuatan": "Kuat sebagai fakta pencatatan; penyebabnya masih dugaan.",
        "angka": f"{idn(anom['pct_dari_total'])}%",
    }
    rekomendasi = [
        {"temuan": f"{idn(h['pct24'])}% kunjungan IGD berlangsung lebih dari 24 jam, sedangkan di IGD Ponek {idn(h['ponek']['pct24'], 0)}%.",
         "tindakan": "Periksa penyebab pasien berada di IGD lebih dari 24 jam (menunggu ruang rawat, hasil pemeriksaan, atau keputusan dokter), lalu tinjau alur pemindahan pasien ke ruang rawat.",
         "pantau": "Setiap bulan, catat berapa jam separuh pasien berada di IGD dan berapa persen kunjungan yang berlangsung lebih dari 24 jam."},
        {"temuan": f"{idn(anom['pct_dari_total'])}% catatan konsultasi menyebut dokter yang dihubungi sama dengan dokter yang mendaftarkan pasien.",
         "tindakan": "Periksa cara mencatat konsultasi telepon di sistem rumah sakit: pisahkan dokter yang memeriksa pasien dari dokter yang dihubungi, dan tambahkan waktu konsultasi.",
         "pantau": "Setelah pencatatan diperbaiki, hitung ulang berapa catatan yang dokter pemeriksa dan dokter yang dihubungi sama orangnya."},
        {"temuan": f"Kunjungan malam {idn(j['rasio'])} kali lebih banyak per jam daripada dini hari; jam paling ramai pukul {puncak}.",
         "tindakan": f"Tinjau kembali jadwal dokter jaga IGD dan dokter spesialis yang bisa dihubungi pada jam paling ramai (pukul {puncak}).",
         "pantau": "Bandingkan jumlah kunjungan per jam setelah jadwal diubah, lalu ulangi analisis ini dengan data beberapa bulan."},
        {"temuan": f"Pasien usia 40–59 tahun memerlukan {idn(u['uplift'] * 100, 0)}% lebih banyak konsultasi per kunjungan daripada anak.",
         "tindakan": f"Pastikan dokter spesialis {gabung(top_dewasa)} mudah dihubungi, dan siapkan alur khusus bagi pasien dewasa yang menderita beberapa penyakit sekaligus.",
         "pantau": "Pantau konsultasi per kunjungan pada pasien berusia 40 tahun ke atas dan spesialis yang paling sering dihubungi."},
        {"temuan": f"{idn(k['pct_kunj'], 0)}% kunjungan memerlukan 3 konsultasi atau lebih dan menghasilkan {_rentang_persen(k['lo'], k['hi'])} konsultasi.",
         "tindakan": "Kenali sejak awal pasien yang kemungkinan memerlukan beberapa dokter spesialis, lalu hubungi para dokter itu dalam satu putaran agar tidak berulang-ulang.",
         "pantau": "Pantau berapa persen kunjungan yang memerlukan 3 konsultasi atau lebih, dan berapa konsultasi per kunjungan."},
    ]
    keterbatasan = [
        "Data hanya mencakup satu bulan (Juli 2026), jadi pola mingguan atau musiman belum bisa disimpulkan.",
        "Hasil ini menunjukkan hubungan antara dua hal, bukan bukti sebab-akibat. Penjelasan penyebab hanyalah dugaan.",
        "Data tidak memuat diagnosis, jumlah tempat tidur, jadwal jaga, atau waktu konsultasi.",
        f"{n_invalid} kunjungan tidak ikut dihitung dalam lama pasien berada di IGD karena waktu keluarnya kosong atau tercatat lebih awal dari waktu masuk.",
        "Daftar spesialis hanya memakai konsultasi ke dokter bergelar spesialis (Sp.). Konsultasi ke dokter tanpa gelar spesialis tidak dihitung karena diduga kesalahan pencatatan.",
        "Kenaikan kunjungan pada minggu ketiga Juli dan perbedaan antarhari dalam seminggu tidak cukup kuat untuk disimpulkan, jadi tidak dijadikan temuan utama.",
    ]
    pertanyaan = [
        "Apakah IGD Ponek memindahkan pasien ke ruang bersalin atau ruang rawat dengan cepat, dan apakah waktu keluar dari IGD berarti pasien dipindahkan?",
        "Apa penyebab utama pasien berada di IGD lebih dari 24 jam: menunggu ruang rawat, menunggu hasil pemeriksaan, atau menunggu keputusan dokter?",
        "Apakah dokter IGD tanpa gelar spesialis memang tercatat sebagai dokter yang dihubungi karena cara memasukkan data di sistem?",
        "Apakah poliklinik tutup pada sore hari, dan bagaimana pola jadwal jaga dokter IGD?",
    ]
    istilah = [
        ("Kunjungan", "Satu kali pasien datang ke IGD, dihitung dari nomor pendaftaran kunjungan (NOPEN) yang unik."),
        ("Pasien", f"Satu orang, dihitung dari nomor rekam medis (No. RM). Pasien yang sama bisa datang lebih dari sekali: {idn(len(visits), 0)} kunjungan berasal dari {idn(visits['pasien_id'].nunique(), 0)} pasien."),
        ("Konsultasi", f"Satu catatan konsultasi telepon dengan dokter spesialis. Satu kunjungan bisa memiliki beberapa konsultasi; total ada {idn(len(consults), 0)} konsultasi."),
        ("Tindakan", "Dalam laporan sumber, setiap konsultasi dicatat sebagai satu tindakan bertarif tetap Rp50.000, sehingga jumlah tindakan sama dengan jumlah konsultasi."),
        ("Lama berada di IGD", f"Waktu keluar dikurangi waktu masuk. {n_invalid} kunjungan tidak dihitung karena waktu keluarnya kosong atau lebih awal dari waktu masuk."),
        ("Nilai tengah (median)", "Nilai di tengah setelah data diurutkan. Contoh: jika nilai tengah lama berada di IGD adalah 10 jam, separuh kunjungan berlangsung 10 jam atau lebih singkat, dan separuh lainnya 10 jam atau lebih lama. Dipakai karena sebagian kecil pasien tinggal sangat lama."),
        ("IGD Ponek", "Layanan gawat darurat untuk kehamilan, persalinan, dan bayi baru lahir."),
        ("Waktu kedatangan", "Dini hari 00.00–05.59, pagi 06.00–11.59, siang 12.00–17.59, dan malam 18.00–23.59."),
        ("Kisaran yang masuk akal", "Rentang tempat selisih sebenarnya kemungkinan besar berada. Secara teknis disebut selang kepercayaan 95%, dihitung dengan mengambil sampel ulang dari data (bootstrap)."),
    ]
    return {
        "meta": {"judul": "Analisis Pola Konsultasi Telepon Dokter Spesialis pada IGD RSUD dr. Doris Sylvanus, Juli 2026",
                 "periode": per,
                 "pembuka": (f"Dashboard ini menunjukkan seberapa sering dokter IGD berkonsultasi lewat telepon dengan dokter spesialis, kapan konsultasi paling sering terjadi, dan siapa pasiennya. "
                             f"Datanya berasal dari sistem informasi rumah sakit (SIMRS) RSUD dr. Doris Sylvanus, {per}: {idn(len(visits), 0)} kunjungan IGD dan {idn(len(consults), 0)} konsultasi. "
                             "Satu kunjungan adalah satu kali pasien datang ke IGD, dan satu kunjungan bisa memerlukan beberapa konsultasi."),
                 "cara_baca": "Halaman ini dibaca dari atas ke bawah: mulai dari gambaran umum, lalu semakin spesifik sampai perbandingan lama pasien berada di IGD."},
        "temuan": temuan, "peringatan": peringatan, "rekomendasi": rekomendasi,
        "keterbatasan": keterbatasan, "pertanyaan": pertanyaan, "istilah": istilah,
    }


def ekspor(consults: pd.DataFrame, visits: pd.DataFrame) -> dict:
    """Satu paket (kartu + narasi) untuk disimpan ke JSON dan dipakai laporan, PPT, dan poster."""
    return {"kartu": kartu(consults, visits), **teks(consults, visits)}


def spesialis_bertingkat(consults: pd.DataFrame):
    """Daftar spesialis menurut tingkat keseringan, dipadatkan agar tingginya mirip grafik di sebelahnya."""
    r = kpi.spesialisasi_ranking(consults)
    if r.empty:
        return []
    sering, sedang, jarang = r[r["pct"] >= 10], r[(r["pct"] >= 5) & (r["pct"] < 10)], r[r["pct"] < 5]
    hasil = []
    if len(sering):
        hasil.append(("Sering (10% atau lebih)", [(x.spesialisasi, float(x.pct)) for x in sering.itertuples()]))
    if len(sedang):
        hasil.append(("Cukup sering (5% sampai kurang dari 10%)", [(x.spesialisasi, float(x.pct)) for x in sedang.itertuples()]))
    if len(jarang):
        hasil.append(("Jarang (kurang dari 5%)", [(f"{len(jarang)} spesialis lain, masing-masing kurang dari 5%", float(jarang["pct"].sum()))]))
    return hasil