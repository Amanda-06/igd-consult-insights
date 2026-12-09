"""Format angka, waktu, dan kalimat pendek untuk dashboard (bahasa sehari-hari). Tanpa Streamlit agar mudah diuji."""
from __future__ import annotations

import numpy as np
import pandas as pd

MIN_KUNJUNGAN = 30   # di bawah ini, kesimpulan dianggap tidak layak
MIN_KELOMPOK = 10    # kelompok dengan kunjungan lebih sedikit tidak dibandingkan
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
         "September", "Oktober", "November", "Desember"]
SUMBER = "Sumber: sistem informasi rumah sakit (SIMRS) RSUD dr. Doris Sylvanus"

# Kalimat "cara membaca" yang tampil di bawah grafik (tanpa mengulang angka pada judul grafik)
CARA_BACA = {
    "heatmap": "Setiap kotak adalah satu jam pada satu hari dalam seminggu. Semakin gelap warnanya, semakin banyak kunjungan.",
    "harian": "Batang abu-abu adalah jumlah kunjungan tiap hari. Garis hijau kebiruan adalah rata-rata tujuh hari terakhir, supaya naik turun harian lebih mudah dilihat.",
    "usia_sebaran": "Setiap batang adalah kelompok umur sepuluh tahun. Batang hijau kebiruan menandai pasien berusia 40 tahun ke atas.",
    "usia_konsultasi": "Batang hijau kebiruan adalah kelompok usia dengan konsultasi terbanyak per kunjungan. Garis putus-putus adalah rata-rata seluruh pasien.",
    "kompleks": "Batang hijau kebiruan adalah kunjungan yang memerlukan 3 konsultasi atau lebih. Angka di atas batang adalah persentase dari seluruh kunjungan.",
    "lama": "Panel kiri menunjukkan waktu yang dilewati separuh kunjungan atau kurang. Panel kanan menunjukkan persentase kunjungan yang berlangsung lebih dari 24 jam.",
    "lama_blok": "Setiap batang adalah waktu yang dilewati separuh kunjungan atau kurang, menurut waktu pasien datang. Dua panel memakai skala yang sama.",
    "sebaran": "Kotak menunjukkan separuh kunjungan yang berada di tengah, garis di dalam kotak adalah nilai tengah, dan setiap titik adalah satu kunjungan.",
    "dokter": "Setiap batang adalah satu dokter yang mendaftarkan pasien (nama diganti kode). Lima batang teratas berwarna hijau kebiruan.",
}


def idn(x, nd: int = 1) -> str:
    """Format angka gaya Indonesia: 1344 -> '1.344', 16.8 -> '16,8'. Kosong -> '-'."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "-"
    s = f"{x:,.{nd}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def durasi(jam) -> str:
    """16.77 jam -> '16 jam 46 menit'; 0.5 jam -> '30 menit'."""
    if jam is None or (isinstance(jam, float) and np.isnan(jam)):
        return "-"
    total = int(round(float(jam) * 60))
    j, m = divmod(total, 60)
    if j == 0:
        return f"{m} menit"
    return f"{j} jam" if m == 0 else f"{j} jam {m} menit"


def gabung(items) -> str:
    """['A', 'B'] -> 'A dan B'; ['A', 'B', 'C'] -> 'A, B, dan C'."""
    items = list(items)
    if len(items) <= 1:
        return items[0] if items else ""
    if len(items) == 2:
        return f"{items[0]} dan {items[1]}"
    return ", ".join(items[:-1]) + f", dan {items[-1]}"


def satu_dari(pct: float) -> str:
    """25.2 -> '1 dari 4'."""
    return f"1 dari {max(1, round(100 / pct))}"


def tgl(ts, tahun: bool = False) -> str:
    ts = pd.Timestamp(ts)
    return f"{ts.day} {BULAN[ts.month - 1]}" + (f" {ts.year}" if tahun else "")


def periode(visits: pd.DataFrame) -> str:
    """Rentang tanggal data, mis. '1–31 Juli 2026'."""
    if visits.empty:
        return "-"
    a, b = pd.Timestamp(visits["tanggal"].min()), pd.Timestamp(visits["tanggal"].max())
    if a.date() == b.date():
        return tgl(a, True)
    if (a.year, a.month) == (b.year, b.month):
        return f"{a.day}–{b.day} {BULAN[a.month - 1]} {a.year}"
    return f"{tgl(a)} – {tgl(b, True)}" if a.year == b.year else f"{tgl(a, True)} – {tgl(b, True)}"


def rentang_jam(jam) -> list[str]:
    """[11, 17, 18, 19, 20] -> ['11.00–11.59', '17.00–20.59'] (jam berurutan digabung)."""
    jam, hasil, mulai, prev = sorted(jam), [], None, None
    for h in jam:
        if mulai is None:
            mulai = prev = h
        elif h == prev + 1:
            prev = h
        else:
            hasil.append((mulai, prev))
            mulai = prev = h
    if mulai is not None:
        hasil.append((mulai, prev))
    return [f"{a:02d}.00–{b:02d}.59" for a, b in hasil]


def jenis_kelamin(visits: pd.DataFrame) -> str:
    """Satu kalimat tentang jenis kelamin pasien (menggantikan diagram lingkaran)."""
    if visits.empty:
        return ""
    c = visits["sex"].value_counts(normalize=True) * 100
    return (f"Menurut jenis kelamin, {idn(c.get('L', 0.0))}% kunjungan adalah laki-laki dan {idn(c.get('P', 0.0))}% perempuan "
            f"(dari {idn(len(visits), 0)} kunjungan).")


def usia(label) -> str:
    """'40-59' -> '40–59' (tanda pisah rentang yang konsisten)."""
    return str(label).replace("-", "–")


def persen(x, nd: int = 1) -> str:
    """27.7 -> '27,7%'; 0 -> '0%' (tanpa angka nol di belakang koma)."""
    return "0%" if x is not None and not (isinstance(x, float) and np.isnan(x)) and float(x) == 0 else f"{idn(x, nd)}%"