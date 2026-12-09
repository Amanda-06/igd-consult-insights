"""Filter data untuk dashboard (pandas murni, tanpa Streamlit agar mudah diuji).

Aturan: filter yang kosong / None berarti "semua" (tidak menyaring).
"""
from __future__ import annotations

import pandas as pd


def terapkan(consults: pd.DataFrame, visits: pd.DataFrame, tanggal=None, layanan=None,
             sex=None, usia=None, spesialis=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Saring kunjungan berdasarkan atribut, lalu ikutkan semua konsultasi milik kunjungan tersebut.

    spesialis: hanya kunjungan yang melibatkan SETIDAKNYA SATU spesialisasi terpilih.
    """
    v = visits
    if tanggal:
        awal, akhir = pd.Timestamp(tanggal[0]), pd.Timestamp(tanggal[1])
        v = v[(v["tanggal"] >= awal) & (v["tanggal"] <= akhir)]
    if layanan:
        v = v[v["layanan"].isin(layanan)]
    if sex:
        v = v[v["sex"].isin(sex)]
    if usia:
        v = v[v["kelompok_usia"].isin(usia)]
    if spesialis:
        ids = consults.loc[consults["spesialisasi"].isin(spesialis), "kunjungan_id"].unique()
        v = v[v["kunjungan_id"].isin(ids)]
    c = consults[consults["kunjungan_id"].isin(v["kunjungan_id"])]
    return c, v


def ringkas(tanggal=None, layanan=None, sex=None, usia=None, spesialis=None,
            semua_layanan=(), semua_sex=(), semua_usia=()) -> list[str]:
    """Daftar teks filter yang AKTIF (berbeda dari 'semua'), untuk ditampilkan sebagai label."""
    hasil = []
    if tanggal and len(tanggal) == 2:
        a, b = pd.Timestamp(tanggal[0]), pd.Timestamp(tanggal[1])
        hasil.append(f"Periode: {a:%d %b} – {b:%d %b %Y}")
    if layanan and set(layanan) != set(semua_layanan):
        hasil.append("Layanan: " + ", ".join(layanan))
    if sex and set(sex) != set(semua_sex):
        hasil.append("Jenis kelamin: " + ", ".join({"L": "Laki-laki", "P": "Perempuan"}.get(s, s) for s in sex))
    if usia and set(usia) != set(semua_usia):
        hasil.append("Usia: " + ", ".join(str(u) for u in usia))
    if spesialis:
        hasil.append("Melibatkan: " + ", ".join(spesialis))
    return hasil
