"""Grafik Plotly untuk dashboard dan poster.

Setiap fungsi menerima DataFrame hasil `etl.load_processed()` (boleh sudah difilter) dan mengembalikan `go.Figure`
yang sudah memuat judul, subjudul (objek, periode, jumlah data), dan sumber, sehingga tetap bisa dipahami saat
diunduh atau dicetak sebagai gambar terpisah.

Aturan: satu pesan per grafik, abu-abu untuk konteks, hijau kebiruan (teal) untuk data yang dibahas, label langsung
(tanpa legenda), batang mulai dari nol, nilai penting ditulis pada grafik (tidak bergantung pada hover).
"""
from __future__ import annotations

import textwrap

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from . import kpi
from .narasi import MIN_KUNJUNGAN, SUMBER, durasi, idn, periode, persen, usia as label_usia

# Palet cerah bernuansa rumah sakit. Teks >= 4,5:1 terhadap kertas; tanda grafik >= 3:1.
PALETTE = {
    "paper": "#F4FAFB",      # latar halaman
    "panel": "#E1F0F2",      # latar sidebar dan expander
    "border": "#C5DCE0",     # garis tepi kartu (dekoratif)
    "ink": "#10303C",        # teks utama
    "ink2": "#3F5D69",       # teks sekunder
    "teal": "#0A9AA0",       # data yang dibahas (tanda grafik)
    "teal_text": "#077582",  # teks dan fokus berwarna teal
    "sky": "#2A8DCC",        # pembanding kedua: IGD Ponek
    "gray": "#6E8A97",       # konteks (tanda grafik)
    "red": "#D92D43",        # satu sorotan: batas 24 jam
    "red_text": "#C4243A",   # teks merah
    "grid": "#DCEBEE",       # garis kisi tipis
}
FONT = "'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', sans-serif"
WARNA_LAYANAN = {"IGD": PALETTE["teal"], "IGD Ponek": PALETTE["sky"]}
SKALA_PADAT = [[0.0, "#E1F0F2"], [0.25, "#9ED5D8"], [0.5, "#3FB0B6"], [0.75, "#0A8E96"], [1.0, "#055E69"]]
LAYANAN = ("IGD", "IGD Ponek")
LEBAR = {"penuh": 940, "lebar": 640, "separuh": 450}  # perkiraan lebar (px) untuk memenggal judul


def _rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def _bungkus(teks: str, lebar_px: int, font_px: int) -> str:
    """Pemenggalan judul grafik (Plotly tidak memenggal judul otomatis)."""
    karakter = max(20, int(lebar_px / (font_px * 0.56)))
    return "<br>".join(textwrap.wrap(teks, karakter)) or teks


def _sub(visits: pd.DataFrame, objek: str, tambahan: str = "", n: int | None = None) -> str:
    awal = f"{tambahan} " if tambahan else ""
    return f"{awal}{idn(len(visits) if n is None else n, 0)} {objek}, {periode(visits)}. {SUMBER}."


def _tata(fig: go.Figure, judul: str, sub: str, lebar: str, tinggi: int, kiri: int = 8, kanan: int = 8,
          bawah: int = 8, ekstra_atas: int = 0, horizontal: bool = False, nol: bool = True) -> go.Figure:
    """Gaya seragam: judul dan subjudul di dalam grafik, font 14px ke atas, kisi tipis, tanpa legenda dan tanpa kotak plot."""
    px = LEBAR[lebar] - kiri - kanan
    t, s = _bungkus(judul, px, 18), _bungkus(sub, px, 14)
    atas = int((t.count("<br>") + 1) * 24 + (s.count("<br>") + 1) * 19 + 26 + ekstra_atas)
    fig.update_layout(
        title=dict(text=f"<b>{t}</b><br><span style='font-size:14px;color:{PALETTE['ink2']}'>{s}</span>",
                   x=0, xref="container", xanchor="left", y=1, yref="container", yanchor="top",
                   font=dict(size=18, color=PALETTE["ink"]), pad=dict(t=4)),
        meta={"judul": judul},
        height=tinggi + atas, margin=dict(l=kiri, r=kanan, t=atas, b=bawah),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=14, color=PALETTE["ink"]),
        hoverlabel=dict(bgcolor="white", bordercolor=PALETTE["ink2"], font=dict(family=FONT, size=14, color=PALETTE["ink"])),
        showlegend=False, bargap=0.3, dragmode=False,
    )
    eksa = dict(tickfont=dict(size=14, color=PALETTE["ink2"]), title_font=dict(size=14, color=PALETTE["ink2"]),
                automargin=True, tickangle=0)
    fig.update_xaxes(showgrid=horizontal, gridcolor=PALETTE["grid"], gridwidth=1, zeroline=False,
                     showline=not horizontal, linecolor=PALETTE["grid"], **eksa)
    fig.update_yaxes(showgrid=not horizontal, gridcolor=PALETTE["grid"], gridwidth=1, zeroline=False, showline=False, **eksa)
    if nol:
        if horizontal:
            fig.update_xaxes(rangemode="tozero")
        else:
            fig.update_yaxes(rangemode="tozero")
    return fig


def judul_teks(fig) -> str:
    """Judul grafik sebagai teks biasa (dipakai sebagai judul tersembunyi untuk pembaca layar)."""
    meta = getattr(fig.layout, "meta", None)
    return str(meta.get("judul", "")) if isinstance(meta, dict) else ""


def kosong(pesan: str = "Tidak ada kunjungan untuk kombinasi filter ini.") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=pesan, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False,
                       font=dict(size=15, color=PALETTE["ink2"]))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(height=240, margin=dict(l=8, r=8, t=8, b=8), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", meta={"judul": pesan})
    return fig


def _garis_h(fig: go.Figure, y: float, teks: str, warna_garis: str, warna_teks: str, kanan: bool = True) -> None:
    """Garis acuan horizontal dengan label teks di ujung garis."""
    fig.add_shape(type="line", xref="paper", yref="y", x0=0, x1=1, y0=y, y1=y, line=dict(color=warna_garis, width=2, dash="dash"))
    fig.add_annotation(text=teks, xref="paper", x=1 if kanan else 0, yref="y", y=y, showarrow=False,
                       xanchor="right" if kanan else "left", yanchor="bottom", font=dict(size=14, color=warna_teks))


def _legenda_langsung(fig: go.Figure, baris: list[tuple[str, str]]) -> None:
    """Pengganti legenda: keterangan warna ditulis langsung di area grafik (kanan atas)."""
    for i, (teks, warna) in enumerate(baris):
        fig.add_annotation(text=teks, xref="paper", yref="paper", x=0.99, y=0.99 - i * 0.075, xanchor="right", yanchor="top",
                           showarrow=False, font=dict(size=14, color=warna))


# --------------------------------------------------------------------------- #
# Temuan 1: waktu
# --------------------------------------------------------------------------- #
def heatmap_hari_jam(visits: pd.DataFrame, lebar: str = "penuh") -> go.Figure:
    """Rata-rata kunjungan per jam menurut hari dan jam masuk (satu warna berurutan)."""
    if visits.empty:
        return kosong()
    m = kpi.heatmap_hari_jam(visits, normalize=True)
    z = m.to_numpy(dtype=float)
    cukup = len(visits) >= MIN_KUNJUNGAN
    jam = (visits["jam_masuk"].value_counts(normalize=True) * 100).reindex(range(24), fill_value=0.0)
    j = int(jam.idxmax())
    judul = (f"Kunjungan paling ramai pada pukul {j:02d}.00–{j:02d}.59: {idn(jam.max())}% dari seluruh kunjungan"
             if cukup else "Pada jam berapa IGD paling ramai?")
    sub = _sub(visits, "kunjungan IGD", "Rata-rata kunjungan per jam pada tiap hari dalam seminggu.") if cukup else \
        f"Data terpilih hanya {idn(len(visits), 0)} kunjungan, terlalu sedikit untuk disimpulkan."
    zmaks = float(np.nanmax(z)) if np.isfinite(z).any() else 1.0
    fig = go.Figure(go.Heatmap(
        z=z, x=[f"{int(h):02d}" for h in m.columns], y=list(m.index), colorscale=SKALA_PADAT, zmin=0, zmax=zmaks,
        xgap=2, ygap=2, hoverongaps=False,
        colorbar=dict(thickness=14, len=0.75, tickmode="array", tickvals=[0, zmaks], ticktext=["Lebih sedikit", "Lebih banyak"],
                      tickfont=dict(size=14, color=PALETTE["ink2"]), outlinewidth=0),
        hovertemplate="%{y}, pukul %{x}.00<br>Rata-rata <b>%{z:.1f}</b> kunjungan<extra></extra>",
    ))
    if np.isfinite(z).any():
        r, c = np.unravel_index(np.nanargmax(z), z.shape)
        fig.add_annotation(x=f"{int(m.columns[c]):02d}", y=m.index[r], text=f"{m.index[r]} {int(m.columns[c]):02d}.00: {idn(z[r, c])} kunjungan",
                           showarrow=True, arrowhead=0, arrowcolor=PALETTE["ink"], ax=0, ay=-34,
                           font=dict(size=14, color=PALETTE["ink"]), bgcolor=PALETTE["paper"], borderpad=3)
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title_text="Jam masuk IGD (pukul)", tickmode="array",
                     tickvals=[f"{h:02d}" for h in range(0, 24, 2)], ticktext=[f"{h:02d}" for h in range(0, 24, 2)])
    return _tata(fig, judul, sub, lebar, 330, kanan=130, ekstra_atas=34, nol=False)


def tren_harian(visits: pd.DataFrame, lebar: str = "penuh") -> go.Figure:
    """Kunjungan per hari (abu-abu) dan rata-rata tujuh hari terakhir (hijau kebiruan)."""
    if visits.empty:
        return kosong()
    d = kpi.daily_visits(visits)
    cukup = len(visits) >= MIN_KUNJUNGAN
    judul = (f"Kunjungan harian berkisar {idn(d['kunjungan'].min(), 0)} sampai {idn(d['kunjungan'].max(), 0)}, rata-rata {idn(d['kunjungan'].mean())} per hari"
             if cukup else "Berapa kunjungan per hari?")
    puncak, ujung = d.loc[d["kunjungan"].idxmax()], d.iloc[-1]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=d["tanggal"], y=d["kunjungan"], marker=dict(color=PALETTE["gray"]),
                         hovertemplate="%{x|%d %b %Y}<br><b>%{y}</b> kunjungan<extra></extra>"))
    fig.add_trace(go.Scatter(x=d["tanggal"], y=d["rata_bergerak"], mode="lines", line=dict(color=PALETTE["teal"], width=3),
                             hovertemplate="Rata-rata 7 hari terakhir: <b>%{y:.1f}</b><extra></extra>"))
    fig.add_annotation(x=ujung["tanggal"].strftime("%Y-%m-%d"), y=float(ujung["rata_bergerak"]), text="rata-rata<br>7 hari",
                       showarrow=False, xanchor="left", xshift=10, font=dict(size=14, color=PALETTE["teal_text"]))
    fig.add_annotation(x=puncak["tanggal"].strftime("%Y-%m-%d"), y=float(puncak["kunjungan"]), text=f"paling ramai: {idn(puncak['kunjungan'], 0)}",
                       showarrow=False, yanchor="bottom", yshift=4, font=dict(size=14, color=PALETTE["ink"]))
    fig.update_xaxes(tickformat="%d %b", title_text="Tanggal masuk IGD")
    fig.update_yaxes(title_text="Jumlah kunjungan per hari")
    return _tata(fig, judul, _sub(visits, "kunjungan IGD", "Jumlah kunjungan IGD setiap hari."), lebar, 300, kanan=90, ekstra_atas=14)


# --------------------------------------------------------------------------- #
# Temuan 2: pasien
# --------------------------------------------------------------------------- #
def histogram_usia(visits: pd.DataFrame, lebar: str = "separuh") -> go.Figure:
    """Jumlah kunjungan menurut umur pasien per dekade; usia 40 tahun ke atas berwarna hijau kebiruan."""
    v = visits.dropna(subset=["umur"])
    if v.empty:
        return kosong()
    umur = v["umur"].astype(float)
    batas = np.arange(0, 101, 10)
    jumlah, _ = np.histogram(umur, bins=batas)
    judul = (f"{idn((umur >= 40).mean() * 100, 0)}% kunjungan berasal dari pasien berusia 40 tahun ke atas"
             if len(v) >= MIN_KUNJUNGAN else "Pasien berusia berapa yang datang ke IGD?")
    warna = [PALETTE["teal"] if a >= 40 else PALETTE["gray"] for a in batas[:-1]]
    fig = go.Figure(go.Bar(
        x=batas[:-1] + 5, y=jumlah, width=[9] * len(jumlah), marker=dict(color=warna), text=jumlah,
        textposition="outside", cliponaxis=False, customdata=[f"{a}–{b - 1}" for a, b in zip(batas[:-1], batas[1:])],
        hovertemplate="Usia %{customdata} tahun<br><b>%{y}</b> kunjungan<extra></extra>",
    ))
    _legenda_langsung(fig, [("Hijau kebiruan: 40 tahun ke atas", PALETTE["teal_text"]), ("Abu-abu: di bawah 40 tahun", PALETTE["ink2"])])
    fig.update_xaxes(tickmode="array", tickvals=[int(b) for b in batas], ticktext=[str(int(b)) for b in batas],
                     range=[0, 100], title_text="Umur pasien (tahun)")
    fig.update_yaxes(title_text="Jumlah kunjungan", range=[0, float(jumlah.max()) * 1.18])
    return _tata(fig, judul, _sub(visits, "kunjungan IGD", "Jumlah kunjungan menurut umur pasien.", n=len(v)), lebar, 300)


def konsultasi_per_usia(visits: pd.DataFrame, lebar: str = "separuh") -> go.Figure:
    """Rata-rata konsultasi per kunjungan menurut kelompok usia; kelompok tertinggi berwarna hijau kebiruan."""
    u = kpi.usia_stats(visits)
    u = u[u["kunjungan"] > 0]
    if u.empty:
        return kosong()
    nilai = u["konsultasi_per_kunjungan"].astype(float)
    layak = u[u["kunjungan"] >= 10]
    judul = (f"Konsultasi per kunjungan paling banyak pada pasien usia {label_usia(layak.loc[layak['konsultasi_per_kunjungan'].idxmax(), 'kelompok_usia'])} tahun"
             if len(visits) >= MIN_KUNJUNGAN and len(layak) >= 2 else "Kelompok usia mana yang paling banyak memerlukan konsultasi?")
    warna = [PALETTE["teal"] if x == nilai.max() else PALETTE["gray"] for x in nilai]
    rata = float(visits["n_konsultasi"].mean())
    fig = go.Figure(go.Bar(
        x=[f"{label_usia(k)} tahun<br>{int(n)} kunjungan" for k, n in zip(u["kelompok_usia"].astype(str), u["kunjungan"])], y=nilai,
        marker=dict(color=warna), text=[idn(x, 2) for x in nilai], textposition="outside", cliponaxis=False,
        hovertemplate="%{x}<br><b>%{y:.2f}</b> konsultasi per kunjungan<extra></extra>",
    ))
    _garis_h(fig, rata, f"rata-rata semua usia: {idn(rata, 2)}", PALETTE["ink2"], PALETTE["ink2"], kanan=False)
    fig.update_yaxes(title_text="Konsultasi per kunjungan", range=[0, float(max(nilai.max(), rata)) * 1.3])
    fig.update_xaxes(title_text="Kelompok usia pasien")
    return _tata(fig, judul, _sub(visits, "kunjungan IGD", "Rata-rata konsultasi dalam satu kunjungan."), lebar, 300)


# --------------------------------------------------------------------------- #
# Temuan 3: banyaknya konsultasi
# --------------------------------------------------------------------------- #
def distribusi_konsultasi(visits: pd.DataFrame, lebar: str = "lebar") -> go.Figure:
    """Jumlah kunjungan menurut banyaknya konsultasi; kunjungan dengan 3 konsultasi atau lebih berwarna hijau kebiruan."""
    if visits.empty:
        return kosong()
    d = kpi.distribusi_konsultasi_per_kunjungan(visits)
    judul = (f"{idn((visits['n_konsultasi'] <= 2).mean() * 100, 0)}% kunjungan hanya memerlukan 1–2 konsultasi"
             if len(visits) >= MIN_KUNJUNGAN else "Berapa konsultasi dalam satu kunjungan?")
    warna = [PALETTE["teal"] if n >= 3 else PALETTE["gray"] for n in d["n_konsultasi"]]
    fig = go.Figure(go.Bar(
        x=d["n_konsultasi"].astype(int).astype(str), y=d["kunjungan"], marker=dict(color=warna),
        text=[f"{idn(p, 0)}%" for p in d["pct_kunjungan"]], textposition="outside", cliponaxis=False,
        hovertemplate="%{x} konsultasi<br><b>%{y}</b> kunjungan<extra></extra>",
    ))
    _legenda_langsung(fig, [("Hijau kebiruan: 3 konsultasi atau lebih", PALETTE["teal_text"]), ("Abu-abu: 1–2 konsultasi", PALETTE["ink2"])])
    fig.update_xaxes(title_text="Banyaknya konsultasi dalam satu kunjungan")
    fig.update_yaxes(title_text="Jumlah kunjungan", range=[0, float(d["kunjungan"].max()) * 1.18])
    return _tata(fig, judul, _sub(visits, "kunjungan IGD", "Angka di atas batang: persen dari seluruh kunjungan."), lebar, 320)


# --------------------------------------------------------------------------- #
# Temuan 4: lama pasien berada di IGD
# --------------------------------------------------------------------------- #
def _per_layanan(v: pd.DataFrame) -> pd.DataFrame:
    per = v.groupby("layanan")["los_jam"].agg(n="size", med="median", pct24=lambda s: (s > 24).mean() * 100)
    return per.reindex([l for l in LAYANAN if l in per.index])


def lama_tinggal(visits: pd.DataFrame, lebar: str = "lebar") -> go.Figure:
    """Perbandingan IGD dan IGD Ponek: bar horizontal nilai tengah lama berada di IGD dan persen kunjungan lebih dari 24 jam."""
    v = visits.dropna(subset=["los_jam"])
    if v.empty:
        return kosong("Belum ada kunjungan dengan waktu keluar yang valid.")
    per = _per_layanan(v)
    label = [f"{l}<br>{int(per.loc[l, 'n'])} kunjungan" for l in per.index]
    warna = [WARNA_LAYANAN[l] for l in per.index]
    sub_ratio = ""
    if {"IGD", "IGD Ponek"} <= set(per.index) and per.loc["IGD Ponek", "med"] > 0 and len(v) >= MIN_KUNJUNGAN:
        sub_ratio = f"Pasien IGD berada di IGD {idn(per.loc['IGD', 'med'] / per.loc['IGD Ponek', 'med'])} kali lebih lama daripada pasien IGD Ponek."
    sub = _sub(visits, "kunjungan IGD", f"{sub_ratio} Nilai tengah: separuh kunjungan berlangsung selama waktu ini atau lebih singkat.".strip(), n=len(v))
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, column_widths=[0.6, 0.4], horizontal_spacing=0.05,
                        subplot_titles=("Nilai tengah lama berada di IGD", "Kunjungan lebih dari 24 jam"))
    fig.update_annotations(font=dict(size=15, color=PALETTE["ink"]))
    fig.add_trace(go.Bar(x=per["med"], y=label, orientation="h", marker=dict(color=warna), text=[durasi(x) for x in per["med"]],
                         textposition="outside", cliponaxis=False, hovertemplate="%{y}<br>Nilai tengah <b>%{x:.1f}</b> jam<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Bar(x=per["pct24"], y=label, orientation="h", marker=dict(color=warna), text=[persen(p) for p in per["pct24"]],
                         textposition="outside", cliponaxis=False, hovertemplate="%{y}<br><b>%{x:.1f}%</b> kunjungan<extra></extra>"), row=1, col=2)
    _tata(fig, "Perbandingan lama pasien berada di IGD", sub, lebar, 230, kanan=24, ekstra_atas=28, horizontal=True, nol=False)
    fig.update_xaxes(rangemode="tozero")
    fig.update_xaxes(range=[0, float(per["med"].max()) * 1.6], title_text="Jam", row=1, col=1)
    fig.update_xaxes(range=[0, max(float(per["pct24"].max()), 5.0) * 1.6], title_text="Persen kunjungan", row=1, col=2)
    fig.update_yaxes(autorange="reversed", tickfont=dict(size=15, color=PALETTE["ink"]))
    return fig


def lama_per_waktu(visits: pd.DataFrame, lebar: str = "penuh") -> go.Figure:
    """Nilai tengah lama berada di IGD menurut waktu kedatangan, dua panel dengan skala yang sama."""
    v = visits.dropna(subset=["los_jam"])
    if v.empty:
        return kosong("Belum ada kunjungan dengan waktu keluar yang valid.")
    med = v.pivot_table(index="blok_waktu", columns="layanan", values="los_jam", aggfunc="median", observed=True)
    n = v.pivot_table(index="blok_waktu", columns="layanan", values="los_jam", aggfunc="size", observed=True).fillna(0)
    ada = [l for l in LAYANAN if l in med.columns]
    nilai = {l: med[l].where(n[l] >= 5) for l in ada}
    ymaks = max((float(s.max()) for s in nilai.values() if s.notna().any()), default=0.0)
    if ymaks == 0.0:
        return kosong("Setiap waktu kedatangan punya kurang dari 5 kunjungan, terlalu sedikit untuk dibandingkan.")
    semua = ({"IGD", "IGD Ponek"} <= set(ada)) and bool(((n["IGD"] >= 5) & (n["IGD Ponek"] >= 5)).any()) and \
        bool((med.loc[(n["IGD"] >= 5) & (n["IGD Ponek"] >= 5), "IGD"] > med.loc[(n["IGD"] >= 5) & (n["IGD Ponek"] >= 5), "IGD Ponek"]).all())
    judul = ("Pasien IGD berada di IGD lebih lama daripada pasien IGD Ponek pada semua waktu kedatangan" if semua
             else "Lama berada di IGD menurut waktu kedatangan")
    label = [str(i).replace(" (", "<br>(") for i in med.index]
    fig = make_subplots(rows=1, cols=len(ada), shared_yaxes=True, horizontal_spacing=0.05, subplot_titles=ada)
    fig.update_annotations(font=dict(size=15, color=PALETTE["ink"]))
    for k, lay in enumerate(ada, 1):
        fig.add_trace(go.Bar(
            x=label, y=nilai[lay], marker=dict(color=WARNA_LAYANAN[lay]), text=["" if pd.isna(a) else f"{idn(a)} jam" for a in nilai[lay]],
            textposition="outside", cliponaxis=False, customdata=n[lay],
            hovertemplate="%{x}<br>Nilai tengah <b>%{y:.1f}</b> jam<br>%{customdata} kunjungan<extra></extra>",
        ), row=1, col=k)
    sub = _sub(visits, "kunjungan IGD", "Nilai tengah: separuh kunjungan berlangsung selama waktu ini atau lebih singkat. Waktu dengan kurang dari 5 kunjungan dikosongkan.", n=len(v))
    _tata(fig, judul, sub, lebar, 320, ekstra_atas=28)
    fig.update_yaxes(range=[0, ymaks * 1.22])
    fig.update_yaxes(title_text="Lama berada di IGD (jam)", row=1, col=1)
    fig.update_xaxes(title_text="Waktu pasien datang")
    return fig


def sebaran_lama_tinggal(visits: pd.DataFrame, lebar: str = "lebar") -> go.Figure:
    """Lampiran teknis: sebaran lama berada di IGD pada setiap kunjungan (diagram kotak) dengan garis batas 24 jam."""
    v = visits.dropna(subset=["los_jam"])
    if v.empty:
        return kosong("Belum ada kunjungan dengan waktu keluar yang valid.")
    per = _per_layanan(v)
    ada = list(per.index)
    judul_panel = [f"{l}: nilai tengah {durasi(per.loc[l, 'med'])} ({int(per.loc[l, 'n'])} kunjungan)" for l in ada]
    fig = make_subplots(rows=1, cols=len(ada), shared_yaxes=True, horizontal_spacing=0.05, subplot_titles=judul_panel)
    fig.update_annotations(font=dict(size=15, color=PALETTE["ink"]))
    for k, lay in enumerate(ada, 1):
        s = v.loc[v["layanan"] == lay, "los_jam"].astype(float)
        fig.add_trace(go.Box(y=s, name=lay, boxpoints="all", jitter=0.6, pointpos=0, marker=dict(color=WARNA_LAYANAN[lay], size=5),
                             line=dict(color=WARNA_LAYANAN[lay], width=2), fillcolor=_rgba(WARNA_LAYANAN[lay], 0.15),
                             hovertemplate="%{y:.1f} jam<extra></extra>"), row=1, col=k)
    sub = _sub(visits, "kunjungan IGD", "Setiap titik adalah satu kunjungan. Garis merah putus-putus adalah batas 24 jam.", n=len(v))
    _tata(fig, "Sebaran lama pasien berada di IGD pada setiap kunjungan", sub, lebar, 420, ekstra_atas=28)
    fig.update_xaxes(showticklabels=False)
    fig.update_yaxes(range=[0, max(30.0, float(v["los_jam"].max()) * 1.06)])
    fig.update_yaxes(title_text="Lama berada di IGD (jam)", row=1, col=1)
    _garis_h(fig, 24, "batas 24 jam", PALETTE["red"], PALETTE["red_text"])
    return fig


# --------------------------------------------------------------------------- #
# Lampiran: dokter yang mendaftarkan pasien
# --------------------------------------------------------------------------- #
def dokter_registrasi(visits: pd.DataFrame, n: int = 10, lebar: str = "lebar") -> go.Figure:
    """Kunjungan menurut dokter yang mendaftarkan pasien (diberi kode), urut terbanyak; lima teratas berwarna hijau kebiruan."""
    if visits.empty:
        return kosong()
    r = kpi.reg_doctor_concentration(visits).head(n)
    ke = min(5, len(kpi.reg_doctor_concentration(visits)))
    total = kpi.reg_doctor_concentration(visits)
    judul = f"{ke} dokter mendaftarkan {idn(total['cum_pct'].iloc[ke - 1], 0)}% dari seluruh kunjungan"
    warna = [PALETTE["teal"] if i < 5 else PALETTE["gray"] for i in range(len(r))]
    fig = go.Figure(go.Bar(
        x=r["kunjungan"][::-1], y=r["dokter_reg"][::-1], orientation="h", marker=dict(color=warna[::-1]),
        text=[f"{idn(k, 0)} kunjungan ({idn(p, 0)}%)" for k, p in zip(r["kunjungan"][::-1], r["pct"][::-1])],
        textposition="outside", cliponaxis=False, hovertemplate="%{y}<br><b>%{x}</b> kunjungan<extra></extra>",
    ))
    _tata(fig, judul, _sub(visits, "kunjungan IGD", "Jumlah kunjungan menurut dokter yang mendaftarkan pasien (nama diganti kode)."),
          lebar, 340, kanan=170, horizontal=True, nol=False)
    fig.update_xaxes(visible=False, rangemode="tozero")
    fig.update_yaxes(showgrid=False)
    return fig


def simpan_gambar(fig: go.Figure, path: str, lebar: int = 1400, skala: int = 3) -> None:
    """Simpan grafik sebagai PNG beresolusi tinggi untuk poster (memerlukan paket kaleido)."""
    fig.write_image(path, width=lebar, scale=skala)