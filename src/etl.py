"""ETL: Raw -> Cleaning -> Feature -> Anonymize -> Processed.

Alur utama: `run_pipeline()`. Tiap tahap juga bisa dipanggil sendiri dari notebook.
Satu baris data mentah = satu KONSULTASI; satu kunjungan IGD (NOPEN) bisa punya banyak konsultasi.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, privacy

RENAME = {
    "NO.": "no",
    "TGL MASUK": "tgl_masuk",
    "WAKTU MASUK": "waktu_masuk",
    "TGL KELUAR": "tgl_keluar",
    "WAKTU KELUAR": "waktu_keluar",
    "NO RM": "no_rm",
    "NOPEN": "nopen",
    "NO SEP": "no_sep",
    "NAMA PASIEN": "nama_pasien",
    "SEX": "sex",
    "TGL LAHIR": "tgl_lahir_raw",
    "Nama Dokter Reg": "dokter_reg",
    "Jaminan": "jaminan",
    "Kelas": "kelas",
    "Tgl Tindakan": "tgl_tindakan",
    "Tindakan": "tindakan",
    "Layanan": "layanan",
    "Nilai Tindakan": "nilai_tindakan",
    "Dokter": "konsultan",
}

_SP_PATTERN = re.compile(r"\bSp\s*\.?\s*([A-Za-z](?:\.?[A-Za-z])*)")  # case-sensitive: "Sp"
_UMUR_PATTERN = re.compile(r"\((\d+)\s*Th")


# --------------------------------------------------------------------------- #
# 1. LOAD
# --------------------------------------------------------------------------- #
def _find_header_row(path: Path, probe: int = 30) -> int:
    """Khusus Excel: cari baris header (kolom pertama = 'NO.')."""
    head = pd.read_excel(path, header=None, nrows=probe)
    for i, row in head.iterrows():
        if str(row.iloc[0]).strip().upper() in {"NO", "NO."}:
            return int(i)
    raise ValueError("Baris header (kolom 'NO.') tidak ditemukan di file Excel.")


def _read_csv_raw(path: Path) -> pd.DataFrame:
    """Baca CSV dari SIMRS: delimiter ';' (dideteksi otomatis), semua kolom dibaca sebagai teks.

    dtype=str penting agar '50.000' tidak terbaca sebagai angka 50 dan NO RM / NOPEN
    tidak kehilangan angka nol di depan.
    """
    for enc in ("utf-8-sig", "cp1252"):
        try:
            with open(path, encoding=enc) as f:
                first_line = f.readline()
            sep = ";" if first_line.count(";") >= first_line.count(",") else ","
            return pd.read_csv(
                path, sep=sep, dtype=str, encoding=enc,
                keep_default_na=False, na_values=[""],  # sel kosong -> NaN, tulisan 'NA' tetap teks
            )
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("utf-8/cp1252", b"", 0, 1, f"Encoding file tidak dikenali: {path}")


def load_raw(path: str | Path | None = None) -> pd.DataFrame:
    """Baca data mentah (.csv atau .xlsx). Baris kosong / baris total di bawah dibuang."""
    path = Path(path) if path else config.DATA_RAW / config.RAW_FILENAME
    if not path.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {path}. Taruh file mentah di data/raw/.")

    if path.suffix.lower() == ".csv":
        df = _read_csv_raw(path)
    else:
        df = pd.read_excel(path, header=_find_header_row(path))

    df.columns = [str(c).strip().lstrip("\ufeff") for c in df.columns]
    is_row = pd.to_numeric(df["NO."], errors="coerce").notna()  # baris kosong/total tidak punya nomor
    return df.loc[is_row].reset_index(drop=True)


# --------------------------------------------------------------------------- #
# 2. CLEAN
# --------------------------------------------------------------------------- #
def _clean_text(s: pd.Series) -> pd.Series:
    return s.astype("string").str.replace(r"\s+", " ", regex=True).str.strip()


def _parse_dt(date: pd.Series, time: pd.Series | None = None) -> pd.Series:
    """Parse tanggal (dd-mm-yyyy ATAU dd/mm/yyyy) dan opsional jam (HH:MM:SS)."""
    d = date.astype("string").str.strip().str.replace("/", "-", regex=False)
    if time is None:
        return pd.to_datetime(d, format="%d-%m-%Y", errors="coerce")
    return pd.to_datetime(d + " " + time.astype("string").str.strip(),
                          format="%d-%m-%Y %H:%M:%S", errors="coerce")


def _parse_rupiah(s: pd.Series) -> pd.Series:
    """'50.000' -> 50000. Titik = pemisah ribuan, koma = desimal (format Indonesia)."""
    if pd.api.types.is_numeric_dtype(s):   # Excel sudah memberi angka
        return pd.to_numeric(s, errors="coerce")
    cleaned = (
        s.astype("string").str.replace(r"[^\d,\-]", "", regex=True).str.replace(",", ".", regex=False)
    )
    return pd.to_numeric(cleaned, errors="coerce")


def parse_umur(s: pd.Series) -> pd.Series:
    """Ambil umur (tahun) dari teks '19-08-1964 (61 Th/ 10 bl/ 13 hr)'."""
    return pd.to_numeric(s.astype("string").str.extract(_UMUR_PATTERN)[0], errors="coerce")


def extract_specialty(name) -> tuple[str, str]:
    """Kembalikan (spesialisasi, peran_konsultan) dari gelar pada nama dokter."""
    if name is None or pd.isna(name) or str(name).strip() == "":
        return config.LABEL_TIDAK_ADA, config.LABEL_TIDAK_ADA
    m = _SP_PATTERN.search(str(name))
    if not m:
        if re.match(r"^\s*drg\b", str(name), flags=re.I):
            return config.LABEL_GIGI, "Dokter Umum/IGD"
        return config.LABEL_UMUM, "Dokter Umum/IGD"
    code = m.group(1).replace(".", "").upper()
    if code in config.SPECIALTY_MAP:
        return config.SPECIALTY_MAP[code], "Spesialis"
    if code.startswith("AN"):
        return config.SPECIALTY_MAP["AN"], "Spesialis"
    if code.startswith("THT"):
        return config.SPECIALTY_MAP["THT"], "Spesialis"
    return config.LABEL_LAINNYA, "Spesialis"


def clean_raw(raw: pd.DataFrame) -> pd.DataFrame:
    """Standarkan nama kolom, tipe data, teks, dan tandai masalah kualitas data (flag_*)."""
    df = raw.rename(columns=RENAME).copy()

    for c in ["dokter_reg", "konsultan", "layanan", "sex", "jaminan", "kelas", "tindakan"]:
        df[c] = _clean_text(df[c])

    df["masuk"] = _parse_dt(df["tgl_masuk"], df["waktu_masuk"])
    df["keluar"] = _parse_dt(df["tgl_keluar"], df["waktu_keluar"])
    df["tgl_tindakan"] = _parse_dt(df["tgl_tindakan"])
    df["nilai_tindakan"] = _parse_rupiah(df["nilai_tindakan"])

    df["umur"] = parse_umur(df["tgl_lahir_raw"])
    df["kelompok_usia"] = pd.cut(df["umur"], config.USIA_BINS, labels=config.USIA_LABELS)

    sp = df["konsultan"].map(extract_specialty)
    df["spesialisasi"] = sp.map(lambda t: t[0])
    df["peran_konsultan"] = sp.map(lambda t: t[1])

    # --- flag kualitas data (DQA) ---
    key = lambda s: s.str.upper().str.replace(r"\s+", " ", regex=True).str.strip()
    df["flag_keluar_kosong"] = df["keluar"].isna()
    df["flag_los_negatif"] = (df["keluar"] < df["masuk"]).fillna(False)
    df["flag_sep_kosong"] = df["no_sep"].isna()
    df["flag_konsultan_kosong"] = df["konsultan"].isna()
    df["flag_konsultan_sama_reg"] = (key(df["konsultan"]) == key(df["dokter_reg"])).fillna(False)
    df["flag_tindakan_beda_hari"] = (
        df["tgl_tindakan"].dt.normalize() != df["masuk"].dt.normalize()
    ).fillna(False)
    # Tanggal layak untuk tren tindakan bila berada dalam rentang kunjungan yang valid.
    valid = (df["keluar"] >= df["masuk"]) & df["tgl_tindakan"].between(
        df["masuk"].dt.normalize(), df["keluar"].dt.normalize()
    )
    df["tanggal_tindakan_valid"] = df["tgl_tindakan"].where(valid)

    # konsultasi ke dokter yang sama, pada kunjungan dan tanggal yang sama (kemunculan ke-2 dst.)
    df["flag_duplikat_konsultasi"] = (
        df.duplicated(subset=["nopen", "konsultan", "tgl_tindakan"], keep="first")
        & df["konsultan"].notna()
    )
    return df


# --------------------------------------------------------------------------- #
# 3. ANONYMIZE
# --------------------------------------------------------------------------- #
def anonymize(clean: pd.DataFrame, salt: str | None = None) -> pd.DataFrame:
    """Buang/ganti semua data pribadi. Hasilnya aman untuk analisis dan GitHub."""
    salt = salt or privacy.get_salt()
    df = clean.copy()
    df["kunjungan_id"] = privacy.hash_ids(df["nopen"], salt, prefix="K")
    df["pasien_id"] = privacy.hash_ids(df["no_rm"], salt, prefix="P")
    df = privacy.pseudonymize_people(df, ["dokter_reg", "konsultan"], prefix="Dokter")

    keep = [
        "kunjungan_id", "pasien_id", "masuk", "keluar", "layanan", "sex", "umur",
        "kelompok_usia", "dokter_reg", "konsultan", "spesialisasi", "peran_konsultan",
        "nilai_tindakan", "tanggal_tindakan_valid",
        "flag_keluar_kosong", "flag_los_negatif", "flag_sep_kosong",
        "flag_konsultan_kosong", "flag_konsultan_sama_reg", "flag_tindakan_beda_hari",
        "flag_duplikat_konsultasi",
    ]
    out = df[keep].copy()
    # flag_konsultan_kosong dihitung dari data asli (sebelum diganti 'Tidak tercatat')
    privacy.assert_no_pii(out)
    return out


# --------------------------------------------------------------------------- #
# 4. PROCESS (level kunjungan)
# --------------------------------------------------------------------------- #
def data_spesialis(consults: pd.DataFrame, visits: pd.DataFrame):
    """Satu catatan per kunjungan, konsultan spesialis dan tanggal tindakan."""
    unik = consults.loc[consults["peran_konsultan"].eq("Spesialis")
                        & ~consults["flag_duplikat_konsultasi"]]
    per_kunjungan = unik.groupby("kunjungan_id")
    hasil = visits.copy()
    for kolom, jumlah in (("n_konsultasi", per_kunjungan.size()),
                          ("n_spesialisasi", per_kunjungan["spesialisasi"].nunique())):
        hasil[kolom] = hasil["kunjungan_id"].map(jumlah).fillna(0).astype(int)
    return unik, hasil


def build_visits(consults: pd.DataFrame) -> pd.DataFrame:
    """Agregasi: 1 baris = 1 kunjungan IGD, lengkap dengan fitur waktu dan lama tinggal."""
    g = consults.groupby("kunjungan_id", sort=False)
    v = g.agg(
        pasien_id=("pasien_id", "first"),
        masuk=("masuk", "first"),
        keluar=("keluar", "first"),
        layanan=("layanan", "first"),
        sex=("sex", "first"),
        umur=("umur", "first"),
        kelompok_usia=("kelompok_usia", "first"),
        dokter_reg=("dokter_reg", "first"),
        n_konsultasi=("konsultan", "size"),
        n_spesialisasi=("spesialisasi", "nunique"),
    ).reset_index()

    los = (v["keluar"] - v["masuk"]).dt.total_seconds() / 3600
    v["flag_los_invalid"] = los.isna() | (los < 0)
    v["los_jam"] = los.where(~v["flag_los_invalid"])  # durasi negatif / kosong -> NaN

    v["tanggal"] = v["masuk"].dt.normalize()
    v["jam_masuk"] = v["masuk"].dt.hour
    v["hari_idx"] = v["masuk"].dt.dayofweek
    v["hari"] = v["hari_idx"].map(dict(enumerate(config.HARI)))
    v["minggu_ke"] = (v["masuk"].dt.day - 1) // 7 + 1
    v["blok_waktu"] = pd.cut(v["jam_masuk"], config.BLOK_BINS, labels=config.BLOK_LABELS)
    return v


# --------------------------------------------------------------------------- #
# 5. PIPELINE + I/O
# --------------------------------------------------------------------------- #
def run_pipeline(raw_path: str | Path | None = None, salt: str | None = None,
                 sample_visits: int = 40, seed: int = 42, verbose: bool = True):
    """Jalankan seluruh ETL dan simpan: interim (ada PII), processed, dan sample (anonim)."""
    for d in (config.DATA_INTERIM, config.DATA_PROCESSED, config.DATA_SAMPLE):
        d.mkdir(parents=True, exist_ok=True)

    raw = load_raw(raw_path)
    clean = clean_raw(raw)
    clean.to_csv(config.DATA_INTERIM / config.INTERIM_FILE, index=False)  # JANGAN di-push

    consults = anonymize(clean, salt=salt)
    visits = build_visits(consults)

    consults.to_csv(config.DATA_PROCESSED / config.CONSULTS_FILE, index=False)
    visits.to_csv(config.DATA_PROCESSED / config.VISITS_FILE, index=False)

    ids = visits["kunjungan_id"].drop_duplicates().sample(
        n=min(sample_visits, len(visits)), random_state=seed
    )
    consults[consults["kunjungan_id"].isin(ids)].to_csv(
        config.DATA_SAMPLE / "consults_sample.csv", index=False)
    visits[visits["kunjungan_id"].isin(ids)].to_csv(
        config.DATA_SAMPLE / "visits_sample.csv", index=False)

    if verbose:
        print(f"Raw            : {len(raw):,} baris")
        print(f"Konsultasi     : {len(consults):,} baris -> {config.CONSULTS_FILE}")
        print(f"Kunjungan      : {len(visits):,} baris -> {config.VISITS_FILE}")
        print(f"LOS tidak valid: {int(visits['flag_los_invalid'].sum())} kunjungan (di-NaN-kan)")
        print(f"Sample         : {len(ids)} kunjungan -> data/sample/")
    return consults, visits


def load_processed(sample: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Baca data processed (atau sample) dengan tipe data yang benar. Dipakai notebook & Streamlit."""
    base = config.DATA_SAMPLE if sample else config.DATA_PROCESSED
    suffix = "_sample" if sample else ""
    consults = pd.read_csv(base / f"consults{suffix}.csv", parse_dates=["masuk", "keluar"])
    visits = pd.read_csv(base / f"visits{suffix}.csv", parse_dates=["masuk", "keluar", "tanggal"])
    for df in (consults, visits):
        df["kelompok_usia"] = pd.Categorical(df["kelompok_usia"], config.USIA_LABELS, ordered=True)
    visits["blok_waktu"] = pd.Categorical(visits["blok_waktu"], config.BLOK_LABELS, ordered=True)
    return consults, visits
