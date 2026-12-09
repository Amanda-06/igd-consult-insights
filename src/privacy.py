"""Anonimisasi data pribadi (PII). Dijalankan SEBELUM data dipakai analisis / di-push."""
from __future__ import annotations

import hashlib
import os

import pandas as pd

from . import config

try:
    from dotenv import load_dotenv

    load_dotenv(config.PROJECT_ROOT / ".env")
except ImportError:  # python-dotenv opsional
    pass

# Kolom yang TIDAK BOLEH ada di data processed / sample / GitHub
PII_COLUMNS = {
    "no_rm", "nopen", "no_sep", "nama_pasien", "tgl_lahir_raw", "tgl_lahir",
    "NO RM", "NOPEN", "NO SEP", "NAMA PASIEN", "TGL LAHIR",
}


def get_salt() -> str:
    salt = os.environ.get("IGD_SALT", "").strip()
    if len(salt) < 16:
        raise RuntimeError(
            "IGD_SALT belum diatur (atau terlalu pendek). Salin .env.example menjadi .env "
            "lalu isi IGD_SALT dengan string acak minimal 16 karakter."
        )
    return salt


def hash_ids(series: pd.Series, salt: str, prefix: str = "", n: int = 10) -> pd.Series:
    """Hash SHA-256 bersalt, dipotong n karakter. NaN tetap NaN."""
    values = series.dropna().astype(str).unique()
    mapping = {
        v: prefix + hashlib.sha256(f"{salt}:{v}".encode()).hexdigest()[:n] for v in values
    }
    out = series.astype(object).where(series.notna(), None)
    return out.map(lambda v: mapping.get(str(v)) if v is not None else None)


def _key(series: pd.Series) -> pd.Series:
    return (
        series.astype("string").str.upper().str.replace(r"\s+", " ", regex=True).str.strip()
    )


def pseudonymize_people(df: pd.DataFrame, cols: list[str], prefix: str = "Dokter") -> pd.DataFrame:
    """Ganti nama orang dengan kode ('Dokter 01', ...) berdasarkan urutan frekuensi.

    Satu pemetaan dipakai untuk semua kolom di `cols`, jadi orang yang sama tetap
    memiliki kode yang sama (mis. sebagai dokter registrasi sekaligus konsultan).
    """
    df = df.copy()
    keys = pd.concat([_key(df[c]) for c in cols]).dropna()
    keys = keys[keys != ""]
    order = keys.value_counts().index.tolist()
    mapping = {k: f"{prefix} {i + 1:02d}" for i, k in enumerate(order)}
    for c in cols:
        df[c] = _key(df[c]).map(mapping).astype(object).fillna(config.LABEL_TIDAK_ADA)
    return df


def assert_no_pii(df: pd.DataFrame) -> None:
    found = PII_COLUMNS.intersection(df.columns)
    if found:
        raise AssertionError(f"Kolom data pribadi masih ada: {sorted(found)}")
