"""KPI dan agregasi untuk dashboard. Semua fungsi menerima DataFrame hasil etl.load_processed()."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


def compute_kpis(consults: pd.DataFrame, visits: pd.DataFrame) -> dict:
    los = visits["los_jam"].dropna()
    n_days = visits["tanggal"].nunique()
    return {
        "total_kunjungan": int(len(visits)),
        "total_konsultasi": int(len(consults)),
        "pasien_unik": int(visits["pasien_id"].nunique()),
        "konsultasi_per_kunjungan": round(len(consults) / len(visits), 2),
        "kunjungan_per_hari": round(len(visits) / n_days, 1),
        "median_los_jam": round(float(los.median()), 1),
        "pct_los_lebih_24jam": round(float((los > 24).mean() * 100), 1),
        "total_nilai_rp": float(consults["nilai_tindakan"].sum()),
    }


def daily_visits(visits: pd.DataFrame, window: int = 7) -> pd.DataFrame:
    """Kunjungan harian (hari tanpa kunjungan = 0) + rata-rata bergerak."""
    rng = pd.date_range(visits["tanggal"].min(), visits["tanggal"].max(), freq="D")
    s = visits.groupby("tanggal").size().reindex(rng, fill_value=0)
    out = s.rename("kunjungan").rename_axis("tanggal").reset_index()
    out["rata_bergerak"] = out["kunjungan"].rolling(window, min_periods=1).mean()
    return out


def weekly_trend(visits: pd.DataFrame) -> pd.DataFrame:
    """Kunjungan per blok 7 hari. Dibagi jumlah hari agar minggu ke-5 (3 hari) adil dibandingkan."""
    days = visits.groupby("minggu_ke")["tanggal"].nunique()
    n = visits.groupby("minggu_ke").size()
    out = pd.DataFrame({"kunjungan": n, "hari": days})
    out["per_hari"] = (out["kunjungan"] / out["hari"]).round(1)
    return out.reset_index()


def heatmap_hari_jam(visits: pd.DataFrame, normalize: bool = True) -> pd.DataFrame:
    """Matriks hari x jam. normalize=True -> RATA-RATA kunjungan per hari-kalender
    (mengoreksi jumlah hari yang berbeda, mis. 4 Senin vs 5 Rabu)."""
    mat = (
        pd.crosstab(visits["hari_idx"], visits["jam_masuk"])
        .reindex(index=range(7), columns=range(24), fill_value=0)
    )
    if normalize:
        cal = pd.date_range(visits["tanggal"].min(), visits["tanggal"].max(), freq="D")
        n_per_weekday = pd.Series(cal.dayofweek).value_counts().reindex(range(7)).astype(float)
        mat = mat.div(n_per_weekday, axis=0)
    mat.index = config.HARI
    return mat


def kunjungan_per_hari_nama(visits: pd.DataFrame) -> pd.DataFrame:
    """Rata-rata kunjungan per hari-kalender menurut nama hari (adil untuk jumlah hari berbeda)."""
    cal = pd.date_range(visits["tanggal"].min(), visits["tanggal"].max(), freq="D")
    n_days = pd.Series(cal.dayofweek).value_counts().reindex(range(7))
    total = visits.groupby("hari_idx").size().reindex(range(7), fill_value=0)
    out = pd.DataFrame({"hari": config.HARI, "kunjungan": total.values, "jumlah_hari": n_days.values})
    out["rata_per_hari"] = (out["kunjungan"] / out["jumlah_hari"]).round(1)
    return out


def distribusi_blok_waktu(visits: pd.DataFrame) -> pd.DataFrame:
    out = visits.groupby("blok_waktu", observed=False).size().rename("kunjungan").reset_index()
    out["pct"] = (out["kunjungan"] / out["kunjungan"].sum() * 100).round(1)
    return out


def los_by_layanan(visits: pd.DataFrame) -> pd.DataFrame:
    v = visits.dropna(subset=["los_jam"])
    out = v.groupby("layanan")["los_jam"].agg(
        kunjungan="size", median="median", rata_rata="mean", p90=lambda s: s.quantile(0.9)
    ).round(1)
    return out.reset_index()


def los_ratio(visits: pd.DataFrame, a: str = "IGD", b: str = "IGD Ponek") -> float:
    """Rasio median lama tinggal layanan a dibanding b (dibagi dari median ASLI, baru dibulatkan)."""
    med = visits.dropna(subset=["los_jam"]).groupby("layanan")["los_jam"].median()
    return round(float(med[a] / med[b]), 1)


def konsentrasi_konsultasi(visits: pd.DataFrame, k: int = 3) -> dict:
    """Berapa % kunjungan dengan >= k konsultasi, dan berapa % total konsultasi yang mereka hasilkan."""
    heavy = visits["n_konsultasi"] >= k
    return {
        "k": k,
        "pct_kunjungan": round(float(heavy.mean() * 100), 1),
        "pct_konsultasi": round(float(visits.loc[heavy, "n_konsultasi"].sum() / visits["n_konsultasi"].sum() * 100), 1),
    }


def distribusi_konsultasi_per_kunjungan(visits: pd.DataFrame) -> pd.DataFrame:
    out = visits["n_konsultasi"].value_counts().sort_index().rename("kunjungan").rename_axis("n_konsultasi").reset_index()
    out["pct_kunjungan"] = (out["kunjungan"] / out["kunjungan"].sum() * 100).round(1)
    out["konsultasi"] = out["n_konsultasi"] * out["kunjungan"]
    out["cum_pct_konsultasi"] = (out["konsultasi"].cumsum() / out["konsultasi"].sum() * 100).round(1)
    return out


def usia_stats(visits: pd.DataFrame) -> pd.DataFrame:
    g = visits.groupby("kelompok_usia", observed=False)["n_konsultasi"].agg(kunjungan="size", konsultasi="sum")
    g["pct_kunjungan"] = (g["kunjungan"] / g["kunjungan"].sum() * 100).round(1)
    g["konsultasi_per_kunjungan"] = (g["konsultasi"] / g["kunjungan"]).round(2)
    return g.reset_index()


def reg_doctor_concentration(visits: pd.DataFrame) -> pd.DataFrame:
    c = visits["dokter_reg"].value_counts().rename("kunjungan").rename_axis("dokter_reg").reset_index()
    c["pct"] = (c["kunjungan"] / c["kunjungan"].sum() * 100).round(1)
    c["cum_pct"] = c["pct"].cumsum().round(1)
    return c


def spesialisasi_ranking(consults: pd.DataFrame, exclude_non_specialist: bool = True) -> pd.DataFrame:
    df = consults
    if exclude_non_specialist:
        df = df[df["peran_konsultan"] == "Spesialis"]
    c = df["spesialisasi"].value_counts().rename("konsultasi").rename_axis("spesialisasi").reset_index()
    c["pct"] = (c["konsultasi"] / c["konsultasi"].sum() * 100).round(1)
    c["cum_pct"] = c["pct"].cumsum().round(1)
    return c


def anomali_konsultan_sama_reg(consults: pd.DataFrame) -> dict:
    """Konsultasi yang dicatat dokter yang sama dengan dokter registrasi (kemungkinan artefak pencatatan)."""
    flag = consults["flag_konsultan_sama_reg"]
    non_sp = consults["peran_konsultan"] == "Dokter Umum/IGD"  # dokter tanpa gelar Sp. (dokter kosong dikecualikan)
    return {
        "baris_sama_reg": int(flag.sum()),
        "pct_dari_total": round(float(flag.mean() * 100), 1),
        "baris_non_spesialis": int(non_sp.sum()),
        "pct_dari_non_spesialis": round(float(flag[non_sp].mean() * 100), 1) if non_sp.any() else 0.0,
    }
