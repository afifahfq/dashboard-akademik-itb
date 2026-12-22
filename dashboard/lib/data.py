"""Pemuat data (CSV -> pandas, di-cache). Semua halaman membaca data lewat sini."""
from pathlib import Path
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
RAW, DER, CFG = ROOT / "data/raw", ROOT / "data/derived", ROOT / "config"
LENGKAP_MAX = 2022          # angkatan terakhir yang 8 semesternya sudah selesai (snapshot 26 Okt 2026)
SNAPSHOT, SEMESTER = "26 Okt 2026", "Ganjil 2026/2027"
TINGGI, SEDANG = 45, 25     # ambang skor risiko (lihat plan/02_data_generation_plan.md)
JALUR = ["SNBP", "SNBT", "Mandiri"]


def _raw(name):
    p = RAW / name
    return p if p.exists() else p.with_name(name + ".gz")   # versi online menyimpan CSV mentah sebagai .csv.gz (batas upload GitHub 25 MB)


@st.cache_data
def prodi():
    return pd.read_csv(CFG / "ref_prodi.csv", dtype={"kode_prodi": str})


@st.cache_data
def fakultas():
    return prodi().drop_duplicates("kode_fakultas")[["kode_fakultas", "nama_fakultas"]].reset_index(drop=True)


@st.cache_data
def dosen():
    d = pd.read_csv(CFG / "ref_dosen.csv", dtype={"kode_prodi": str})
    d = d.merge(prodi()[["kode_prodi", "nama_prodi", "kode_fakultas"]], on="kode_prodi")
    d["label"] = d.nama_dosen + " (" + d.nama_prodi + ")"
    return d.sort_values(["nama_prodi", "nama_dosen"]).reset_index(drop=True)


@st.cache_data
def yield_seg():
    return pd.read_csv(DER / "yield_segmen.csv", dtype={"kode_unit": str})


@st.cache_data
def prediksi():
    return pd.read_csv(DER / "prediksi_kelulusan.csv", dtype={"kode_prodi": str}).merge(
        prodi()[["kode_prodi", "nama_prodi", "kode_fakultas"]], on="kode_prodi")


@st.cache_data
def risiko():
    return pd.read_csv(DER / "skor_risiko.csv", dtype={"nim": str, "kode_prodi": str})


@st.cache_data
def acuan():
    return pd.read_csv(DER / "jalur_acuan.csv", dtype={"kode_prodi": str})


@st.cache_data
def mahasiswa():
    m = pd.read_csv(_raw("mahasiswa.csv"), dtype={"nim": str, "kode_prodi": str})
    p = pd.read_csv(_raw("pendaftar.csv"), usecols=["id_pendaftar", "jalur", "akreditasi_sekolah", "penerima_beasiswa", "is_3T", "wilayah"])
    return m.merge(p, on="id_pendaftar", how="left")


@st.cache_data
def registrasi():
    return pd.read_csv(_raw("registrasi_semester.csv"), dtype={"nim": str})


def tingkat(skor):
    return "Tinggi" if skor >= TINGGI else "Sedang" if skor >= SEDANG else "Rendah"


def fmt(x, d=2):
    """Angka berformat Indonesia (koma desimal)."""
    return "–" if x is None or pd.isna(x) else f"{x:.{d}f}".replace(".", ",")


@st.cache_data
def studi():
    """Satu baris per mahasiswa: profil masuk + hasil studi (masa studi, predikat)."""
    m = mahasiswa().merge(prodi()[["kode_prodi", "nama_prodi"]], on="kode_prodi")
    l = pd.read_csv(_raw("lulus.csv"), dtype={"nim": str}, usecols=["nim", "masa_studi_semester", "predikat"])
    m = m.merge(l, on="nim", how="left")
    m["is3T_s"] = m.is_3T.map({True: "3T", False: "non-3T"})
    return m


@st.cache_data
def funnel():
    return pd.read_csv(DER / "funnel.csv", dtype={"kode_unit": str})
