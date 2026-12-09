"""Konfigurasi terpusat: path, label, dan pemetaan spesialisasi."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_INTERIM = PROJECT_ROOT / "data" / "interim"
DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
DATA_SAMPLE = PROJECT_ROOT / "data" / "sample"

RAW_FILENAME = "Volume_Tindakan_Perpasien_IGD_RSUD_Dr__Doris_Sylvanus.csv"
INTERIM_FILE = "cleaned_with_pii.csv"      # berisi data pribadi -> tidak di-push
CONSULTS_FILE = "consults.csv"             # 1 baris = 1 konsultasi (anonim)
VISITS_FILE = "visits.csv"                 # 1 baris = 1 kunjungan IGD (anonim)

HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
USIA_BINS = [-1, 17, 39, 59, 200]
USIA_LABELS = ["0-17", "18-39", "40-59", "60+"]
BLOK_BINS = [-1, 5, 11, 17, 23]
BLOK_LABELS = ["Dini (00-05)", "Pagi (06-11)", "Siang (12-17)", "Malam (18-23)"]

# Kode gelar "Sp.xxx" (tanpa titik/spasi, huruf besar) -> nama spesialisasi
SPECIALTY_MAP = {
    "PD": "Penyakit Dalam",
    "JP": "Jantung & Pembuluh Darah",
    "AN": "Anestesi",
    "A": "Anak",
    "OG": "Obstetri & Ginekologi",
    "S": "Saraf",
    "N": "Saraf",
    "B": "Bedah Umum",
    "BS": "Bedah Saraf",
    "BTKV": "Bedah Toraks & Kardiovaskular",
    "BPRE": "Bedah Plastik",
    "BA": "Bedah Anak",
    "BM": "Bedah Mulut",
    "OT": "Ortopedi",
    "P": "Paru",
    "M": "Mata",
    "THT": "THT-KL",
    "KJ": "Kedokteran Jiwa",
    "KK": "Kulit & Kelamin",
    "KF": "Kedokteran Forensik",
    "KFR": "Rehabilitasi Medik",
    "RAD": "Radiologi",
    "U": "Urologi",
}
LABEL_UMUM = "Dokter Umum/IGD (tanpa gelar Sp.)"
LABEL_GIGI = "Dokter Gigi (tanpa gelar Sp.)"
LABEL_LAINNYA = "Spesialis Lainnya"
LABEL_TIDAK_ADA = "Tidak tercatat"

# Palet warna konsisten (dipakai charts / dashboard)
COLORS = {
    "primary": "#0F766E",
    "accent": "#F97316",
    "alert": "#DC2626",
    "muted": "#94A3B8",
    "dark": "#0F172A",
    "light": "#E8F1F2",
}