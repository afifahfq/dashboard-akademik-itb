# Dashboard Akademik ITB (data sintetis)

Dashboard Streamlit untuk memantau penerimaan, kelulusan, dan mahasiswa bimbingan, dibuat untuk mata kuliah
IF6140 Visualisasi dan Narasi Data, Institut Teknologi Bandung.

> **Data sintetis.** Semua data dibuat oleh skrip dengan format yang meniru data akademik ITB.
> Jumlah per tahun dan per jalur disesuaikan dengan angka publik ITB, tetapi data per mahasiswa tidak nyata.
> Temuan di dashboard tidak berlaku untuk ITB yang sebenarnya.

## Halaman

| Halaman | Pengguna | Pertanyaan yang dijawab |
| --- | --- | --- |
| Overview | Pimpinan | Bagaimana kondisi penerimaan dan kelulusan secara umum, dan bagian mana yang perlu ditindaklanjuti? |
| Penerimaan | Pimpinan | Berapa calon yang diterima benar-benar mendaftar ulang, dan unit penerimaan mana yang rendah atau menurun? |
| Kelulusan | Pimpinan | Apakah mahasiswa lulus tepat waktu sesuai yang diharapkan dari profil masuknya? |
| Mahasiswa Bimbingan | Dosen wali | Mahasiswa bimbingan mana yang perlu didahulukan, dan bagaimana progresnya dibanding lulusan yang tepat waktu? |

## Menjalankan di komputer sendiri

Butuh Python 3.9 atau lebih baru.

```bash
pip install -r requirements.txt
streamlit run dashboard/Overview.py
```

Jalankan dari folder utama repo agar tema di `.streamlit/config.toml` terbaca.

## Struktur folder

```
.streamlit/config.toml   tema warna
config/                  tabel referensi prodi dan dosen wali
data/raw/                data mentah sintetis (CSV terkompres .csv.gz)
data/derived/            tabel turunan: yield per segmen, prediksi kelulusan, jalur acuan, skor risiko
dashboard/Overview.py    halaman utama
dashboard/pages/         halaman Penerimaan, Kelulusan, dan Mahasiswa Bimbingan
dashboard/lib/           pemuat data, filter, dan komponen bersama
```

## Teknologi

Python, Streamlit, Plotly, pandas, dan numpy.

## Penulis

Afifah Fathimah Qur'ani (23525030), Magister Informatika, Institut Teknologi Bandung.
