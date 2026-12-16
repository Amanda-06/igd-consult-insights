# IGD Nggak Pernah Sepi?

**Pola konsultasi telepon ke dokter spesialis di IGD RSUD dr. Doris Sylvanus**

Amanda Arva Safaraya · UAS Visualisasi Data · Juli 2026

[Buka dashboard interaktif](https://igd-consult-insights.streamlit.app/) · [Lihat dashboard lengkap](docs/visuals/dashboard.png) · [Lihat poster A3](docs/visuals/poster-a3.png)

## 1. Masalah

Saat pasien baru berdatangan, tim IGD juga harus menindaklanjuti konsultasi pasien yang sedang dirawat. Dalam laporan Juli, **262 dari 264 kunjungan dengan dua konsultasi atau lebih melibatkan beberapa bidang spesialis**. Bagaimana tim IGD dapat mengantisipasi kebutuhan koordinasi tersebut pada jam ramai?

Proyek ini menelusuri bidang spesialis yang paling sering dihubungi, profil pasien, waktu kedatangan, serta lama kunjungan di IGD umum dan IGD PONEK. PONEK merupakan layanan kegawatdaruratan untuk ibu dan bayi baru lahir.

## 2. Dataset dan pengolahan

Sumber data berasal dari laporan tindakan konsultasi telepon SIMRS RSUD dr. Doris Sylvanus untuk kunjungan yang dimulai **1–31 Juli 2026**. Cakupan analisis terbatas pada kunjungan dalam laporan tersebut. Satu pasien bisa datang beberapa kali dan satu kunjungan bisa melibatkan beberapa konsultasi.

| Tahap | Hasil | Dasar perhitungan |
| --- | ---: | --- |
| Data awal | 1.345 baris | 19 kolom, termasuk satu baris kosong |
| Catatan tindakan | 1.344 | Setelah menghapus baris kosong |
| Catatan spesialis | 1.054 | Sebanyak 283 catatan dokter umum/IGD dan 7 tanpa nama konsultan disisihkan dari hitungan spesialis |
| Konsultasi spesialis | **1.045** | Catatan dengan kunjungan, konsultan, dan tanggal tindakan yang sama dihitung sekali. Ada 9 pengulangan yang disisihkan |
| Kunjungan | **618** | Berdasarkan nomor pendaftaran unik dari seluruh catatan tindakan, mencakup 592 pasien |
| Kunjungan dengan durasi valid | **603** | Sebanyak 15 kunjungan dengan waktu keluar kosong atau lebih awal dari waktu masuk dikecualikan hanya dari analisis durasi |

**Cara membaca angka di dashboard**

- Rata-rata **32,6 konsultasi per hari** berasal dari 1.010 konsultasi dengan tanggal tindakan valid dalam bulan Juli dibagi 31 hari. Filter periode menggunakan tanggal masuk.
- Empat kunjungan dengan nilai nol tetap tercatat karena tidak ada spesialis yang dapat diidentifikasi setelah penyaringan.
- Lama kunjungan dihitung dari waktu masuk sampai keluar. Dashboard memakai median agar beberapa kunjungan yang sangat panjang tidak mendominasi hasil.

Data yang tersedia di repositori sudah melalui pseudonimisasi. Nama dan nomor identitas langsung tidak disertakan. Data mentah, berkas perantara yang memuat identitas, serta kunci pemrosesan tetap di luar repositori.

## 3. Alat yang digunakan

| Alat | Peran |
| --- | --- |
| Microsoft Excel | Pemeriksaan awal struktur laporan |
| Python, pandas, NumPy | Pemeriksaan kualitas data, pengolahan, dan perhitungan indikator |
| Visual Studio Code dan Jupyter | Pengembangan kode dan eksplorasi data |
| Plotly dan Streamlit | Grafik interaktif, filter, dan publikasi dashboard |
| Canva | Penyusunan poster infografis A3 |

## 4. Dashboard

[![Ringkasan lima indikator dan grafik spesialis yang paling sering dihubungi](docs/visuals/dashboard-preview.png)](https://igd-consult-insights.streamlit.app/)

Lima indikator dan sembilan grafik mengikuti pilihan periode, layanan, jenis kelamin, usia, dan spesialis. Pilihan kosong mencakup semua kategori.

**Coba telusuri satu temuan.** Pada [dashboard](https://igd-consult-insights.streamlit.app/), pilih **Layanan → IGD** dan perhatikan kartu *Lebih dari 24 jam*. Hapus pilihan tersebut, lalu pilih **IGD Ponek**. Persentasenya berubah dari 27,7% menjadi 0%. Grafik terakhir memperlihatkan perbedaan lama kunjungan menurut jam kedatangan.

Filter *Melibatkan spesialis* memilih seluruh kunjungan yang melibatkan bidang tersebut. Konsultasi dengan bidang lain dalam kunjungan yang sama tetap terlihat.

## 5. Temuan utama

| Fokus | Temuan dan maknanya |
| --- | --- |
| Konsultasi | Penyakit Dalam menerima **273 konsultasi (26,1%)**, hampir dua kali Jantung dan Pembuluh Darah (139). Sebanyak **42,7%** kunjungan melibatkan minimal dua konsultasi. Hampir semuanya melibatkan beberapa bidang, sehingga petugas perlu mengoordinasikan tindak lanjut. |
| Profil pasien | Usia 40 tahun ke atas mencakup **68,9% kunjungan** dan **71,4% konsultasi**. Rata-rata konsultasi per kunjungan tertinggi pada usia 60 tahun ke atas (1,78), sedangkan rata-rata laki-laki dan perempuan hampir sama (1,69 dan 1,70). |
| Kedatangan | **389 dari 618 kunjungan (62,9%)** dimulai pukul 12.00–23.59. Dalam dua rentang yang sama panjang, kunjungan malam mencapai 199, sekitar 2,7 kali jumlah kunjungan dini hari (74). |
| Lama kunjungan | Median di IGD umum **16 jam 46 menit**, sedangkan di IGD PONEK **2 jam 15 menit**. Seluruh 152 kunjungan di atas 24 jam terjadi di IGD umum. Proporsinya 152 dari 548 kunjungan valid di IGD umum dan 0 dari 55 di IGD PONEK. |

**Siang dan malam perlu mendapat perhatian khusus.** Pada kedua periode itu, median lama kunjungan di IGD umum mencapai sekitar 18,6 jam, dibandingkan 14,2 jam pada pagi hari. Banyaknya kedatangan bersamaan dengan durasi yang lebih panjang menunjukkan potensi keterbatasan tempat bagi pasien baru.

## 6. Rekomendasi

1. **Koordinasi konsultasi.** Tinjau kesiapan spesialis yang sering dihubungi, terutama Penyakit Dalam. Satukan saran dokter dan tanggung jawab tindak lanjut dalam satu catatan kunjungan.
2. **Pelayanan pasien.** Evaluasi akses fasilitas dan pendampingan bagi pasien lanjut usia yang memerlukan bantuan.
3. **Jadwal jaga.** Bandingkan jumlah kedatangan per jam dengan waktu tunggu pemeriksaan awal dan jumlah petugas sebelum menyesuaikan jadwal.
4. **Alur IGD umum.** Telusuri waktu tunggu hasil pemeriksaan. Untuk pasien yang perlu dirawat inap, ukur waktu sejak keputusan rawat inap hingga pasien pindah ke ruang perawatan.

Data satu bulan ini belum menjelaskan penyebab lamanya kunjungan. Laporan tidak memuat diagnosis, jam respons dokter, ataupun ketersediaan tempat tidur. Tanpa jam konsultasi, catatan berulang pada hari yang sama juga belum tentu merupakan kesalahan pencatatan.

## Poster A3

<a href="docs/visuals/poster-a3.png"><img src="docs/visuals/poster-a3.png" alt="Infografis IGD Nggak Pernah Sepi? Konsultasi, kedatangan, dan lama kunjungan" width="480"></a>

## Berkas proyek

| Lokasi | Isi |
| --- | --- |
| [app/streamlit_app.py](app/streamlit_app.py) | Aplikasi Streamlit |
| [data/processed](data/processed) | consults.csv berisi catatan tindakan dan visits.csv berisi satu baris per kunjungan |
| [data/sample](data/sample) | Sampel 40 kunjungan beserta 86 catatan tindakan terkait |
| [src/etl.py](src/etl.py) dan [src/privacy.py](src/privacy.py) | Pembersihan, pseudonimisasi, agregasi kunjungan, dan pemilihan konsultasi spesialis |
| [src/charts.py](src/charts.py), [src/kpi.py](src/kpi.py), [src/filters.py](src/filters.py) | Grafik, perhitungan indikator, dan filter |
| [docs/visuals](docs/visuals) | Tangkapan layar dan poster |

## Menjalankan dashboard di komputer

Proyek diuji dengan Python 3.12. Jalankan perintah berikut melalui PowerShell.

```powershell
git clone https://github.com/Amanda-06/igd-consult-insights.git
cd igd-consult-insights
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

Pada macOS atau Linux, gunakan `.venv/bin/python` untuk kedua perintah terakhir. Dashboard langsung membaca data hasil pengolahan. Jika berkas tersebut tidak tersedia, aplikasi menggunakan data sampel dan menampilkan pemberitahuan.

Untuk memeriksa hasil analisis tanpa data mentah, jalankan kode berikut dari direktori proyek dalam lingkungan Python yang sama. Fungsi `data_spesialis` menghitung ulang jumlah konsultasi per kunjungan sesuai aturan dashboard.

```python
from src.etl import load_processed, data_spesialis

catatan, kunjungan = load_processed()
spesialis, kunjungan = data_spesialis(catatan, kunjungan)
print(len(kunjungan), len(spesialis))  # 618, 1045
print(spesialis["spesialisasi"].value_counts().head())
print(kunjungan.groupby("layanan")["los_jam"].agg(["count", "median"]))
```
