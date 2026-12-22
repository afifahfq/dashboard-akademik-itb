"""Bagian dosen yang dipakai Overview (ringkas) dan halaman 4 (lengkap)."""
import numpy as np
import pandas as pd
import streamlit as st
from lib import data, ui
from lib.data import TINGGI, SEDANG, fmt

ORDER = {"Rendah": 0, "Sedang": 1, "Tinggi": 2}


def pick(fak="", pr=""):
    d = data.dosen()
    d = d[((d.kode_fakultas == fak) | (fak == "")) & ((d.kode_prodi == pr) | (pr == ""))]
    if st.session_state.get("dosen_id") not in d.id_dosen.tolist():   # default: dosen dengan mahasiswa risiko tinggi terbanyak (supaya demo tidak kosong)
        r = data.risiko()
        t = r[(r.skor >= TINGGI) & r.id_dosen_wali.isin(d.id_dosen)].groupby("id_dosen_wali").size()
        st.session_state["dosen_id"] = t.idxmax() if len(t) else d.id_dosen.iloc[0]
    return st.selectbox("Saya adalah dosen wali", d.id_dosen.tolist(), key="dosen_id",
                        format_func=lambda i: d.set_index("id_dosen").label[i])


@st.cache_data
def _ips_series():
    r = data.registrasi()
    r = r[(r.status_registrasi == "Aktif") & r.ips.notna()]
    return r.groupby("nim").ips.apply(lambda s: [float(x) for x in s])


def load(did):
    R = data.risiko()
    R = R[(R.id_dosen_wali == did)].copy()
    R["tingkat"] = R.skor.map(data.tingkat)
    R["tingkat_prev"] = R.skor_prev.map(lambda v: "" if pd.isna(v) else data.tingkat(v))
    R["naik"] = [t != "" and ORDER[a] > ORDER[t] for a, t in zip(R.tingkat, R.tingkat_prev)]
    R["perubahan"] = ["▲ naik" if n else ("▼ turun" if (t != "" and ORDER[a] < ORDER[t]) else "● tetap") for n, a, t in zip(R.naik, R.tingkat, R.tingkat_prev)]
    R["email"] = R.nim.map(data.mahasiswa().set_index("nim").email)
    R["cuti"] = R.status_terakhir == "Cuti"
    R["tren"] = R.nim.map(_ips_series())
    return R.reset_index(drop=True)


def kpis(R):
    tinggi, tprev = int((R.skor >= TINGGI).sum()), int((R.skor_prev >= TINGGI).sum())
    angk = sorted(R.angkatan.unique())
    c = st.columns(4)
    with c[0].container(border=True):
        st.metric("Mahasiswa bimbingan aktif", len(R))
        st.caption(f"{len(angk)} angkatan ({', '.join(map(str, angk))})")
    with c[1].container(border=True):
        st.metric("Risiko tinggi", tinggi, help=f"Mahasiswa dengan skor risiko {TINGGI} ke atas.")
        st.caption("perlu perhatian segera")
    with c[2].container(border=True):
        st.metric("Skor naik tingkat", int(R.naik.sum()), help="Rendah → Sedang/Tinggi atau Sedang → Tinggi dibanding semester lalu")
        st.caption("perlu dihubungi lebih dulu" if R.naik.sum() else "tidak ada kenaikan")
    with c[3].container(border=True):
        st.metric("Sedang cuti", int(R.cuti.sum()))
        st.caption(f"Semester {data.SEMESTER}")


def _color(v):
    return {"Tinggi": "background-color:#FBE4DA;color:#8A2F07;font-weight:600", "Sedang": "background-color:#FDF1CC;color:#6B4A00;font-weight:600",
            "Rendah": "background-color:#DDF1EC;color:#0B5A53;font-weight:600"}.get(v, "")


def table(R, height=420, selectable=False, key="d1"):
    """Tabel D1. Mengembalikan indeks baris terpilih (posisi pada R) bila selectable."""
    v = pd.DataFrame({"Nama": R.nama, "NIM": R.nim, "Angk.": R.angkatan, "Risiko": R.tingkat, "Skor": R.skor.astype(int),
                      "IPK": R.ipk.map(lambda x: fmt(x, 2)), "Email": "mailto:" + R.email})
    # IPK sebagai teks berkoma; panjangnya selalu "d,dd" jadi urutan klik kolom tetap benar
    cfg = {"IPK": st.column_config.TextColumn(width="small"), "Skor": st.column_config.NumberColumn(format="%d", width="small", help="Warna menunjukkan tingkat risiko: merah tinggi, kuning sedang, hijau rendah"),
           "Nama": st.column_config.TextColumn(width="medium"), "Email": st.column_config.LinkColumn("Email", display_text=r"mailto:(.*)", help="Klik untuk membuka email baru ke mahasiswa"), "NIM": st.column_config.TextColumn(width="small"), "Angk.": st.column_config.NumberColumn(width="small", format="%d")}
    kw = dict(hide_index=True, width="stretch", height=min(height, 36 * len(R) + 38), column_config=cfg, column_order=["Nama", "NIM", "Angk.", "Skor", "IPK", "Email"])
    sty = v.style.apply(lambda s: [_color(t) for t in v["Risiko"]], subset=["Skor"])
    if selectable:
        ev = st.dataframe(sty, on_select="rerun", selection_mode="single-row", key=key, **kw)
        return ev.selection.rows[0] if ev.selection.rows else None
    st.dataframe(sty, **kw)
