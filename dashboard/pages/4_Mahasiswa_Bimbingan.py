"""Halaman 4 — Mahasiswa Bimbingan: D1 (daftar prioritas, kiri) + D2 (progres individu, kanan)."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from lib import data, dosen as dv, ui

ui.page("Mahasiswa Bimbingan")
ui.sidebar_brand()
with st.sidebar:
    st.markdown("**FILTER**")
    fak, pr = ui.unit_select()
    st.caption("Mempersempit daftar dosen wali.")
ui.sidebar_foot()

did = dv.pick(fak, pr)
d = data.dosen().set_index("id_dosen").loc[did]
R = dv.load(did)
st.caption(f"ITB › {d.kode_fakultas} › {d.nama_prodi}")
st.title("Mahasiswa Bimbingan")
st.markdown("Mahasiswa bimbingan mana yang perlu didahulukan, dan bagaimana progresnya dibanding lulusan yang tepat waktu?")
dv.kpis(R)

# ------------------------------------------------------------------ D1
with st.container(border=True):
    st.subheader("Prioritas Bimbingan")
    st.caption("Klik satu baris untuk melihat progres mahasiswa itu. Klik judul kolom untuk mengurutkan.")
    f1, f2, f3 = st.columns(3)
    angk = f1.multiselect("Angkatan", sorted(R.angkatan.unique()), default=[], placeholder="Semua angkatan")
    ris = f2.multiselect("Tingkat risiko", ["Tinggi", "Sedang", "Rendah"], default=[], placeholder="Semua tingkat")
    q = f3.text_input("Cari nama atau NIM", placeholder="mis. Alya atau 1012")
    V = R[(R.angkatan.isin(angk) | (not angk)) & (R.tingkat.isin(ris) | (not ris))]
    if q:
        V = V[V.nama.str.contains(q, case=False) | V.nim.str.contains(q)]
    V = V.sort_values("skor", ascending=False).reset_index(drop=True)
    st.caption(f"{len(V)} dari {len(R)} mahasiswa")
    pos = dv.table(V, height=460, selectable=True, key="d1_table") if len(V) else None
    if not len(V):
        st.info("Tidak ada mahasiswa yang cocok dengan filter.")
    with st.expander("Bagaimana skor risiko dihitung?"):
        st.markdown("Skor (0–100) dihitung dari riwayat akademik sampai semester terakhir yang sudah ada nilainya. Skor makin tinggi bila:\n"
                    "- IPK di bawah 3,00. Makin rendah IPK, makin tinggi skornya.\n"
                    "- SKS yang sudah lulus tertinggal dari lulusan tepat waktu prodi ini di semester yang sama.\n"
                    "- IP semester turun dibanding semester sebelumnya, apalagi bila turun dua semester berturut-turut.\n"
                    "- Pernah cuti.\n"
                    "- Belum lulus TPB setelah tahun pertama.\n\n"
                    f"Risiko tinggi berarti skor {data.TINGGI} ke atas, sedang {data.SEDANG}–{data.TINGGI - 1}, dan rendah di bawah {data.SEDANG}.")

# ------------------------------------------------------------------ D2
if pos is None or pos >= len(V):
    st.stop()
with st.container(border=True):
    st.subheader("Progres Individu")
    row = V.iloc[pos]
    m = data.mahasiswa().set_index("nim").loc[row.nim]
    reg = data.registrasi()
    mine = reg[reg.nim == row.nim].sort_values("semester_ke")
    now, graded = int(mine.semester_ke.max()), int(row.semester_ke)
    bea = "tanpa beasiswa" if pd.isna(m.penerima_beasiswa) or m.penerima_beasiswa == "Tidak" else f"penerima {m.penerima_beasiswa if m.penerima_beasiswa != 'Beasiswa lain' else 'beasiswa lain'}"
    prof = " · ".join([m.jalur, f"akreditasi sekolah {m.akreditasi_sekolah}", bea, m.wilayah.replace("-", "\u2011") + (" (daerah 3T)" if m.is_3T else "")])  # \u2011: nama wilayah tidak terpotong
    colL, colR = st.columns([9, 11], gap="medium")   # kiri: kartu + tabel per semester; kanan (lebih lebar): grafik
    with colL.container(border=True):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):   # nama kiri, label risiko kanan atas
            st.markdown(f"**{row.nama}**")
            st.badge(f"{row.tingkat} {int(row.skor)}", color="red" if row.tingkat == "Tinggi" else "orange" if row.tingkat == "Sedang" else "green")
        st.markdown(f"NIM {row.nim} · angkatan {row.angkatan} · semester ke-{now}")
        st.caption((f"Nilai terakhir: semester {graded}.  \n" if now - graded > 1 else "") + "Profil masuk: " + prof)

    ak = mine[(mine.status_registrasi == "Aktif") & mine.ips.notna()]
    ac = data.acuan()
    ac = ac[ac.kode_prodi == m.kode_prodi].sort_values("semester_ke")
    ac = ac[ac.semester_ke <= 8]
    cohort = reg[reg.nim.isin(data.mahasiswa().query("kode_prodi == @m.kode_prodi and angkatan == @m.angkatan").nim)]
    cohort = cohort[(cohort.status_registrasi == "Aktif") & cohort.ips.notna()].groupby("semester_ke").ipk.agg(["mean", "size"])
    cohort = cohort[cohort["size"] >= 5]["mean"]
    view = colR.segmented_control("Tampilkan", ["IPK", "SKS kumulatif"], default="IPK", key="d2_view",
                                help="Pembandingnya adalah lulusan prodi ini yang lulus tepat waktu (paling lama 8 semester). "
                                     "Garis putus-putus hijau adalah nilai tengahnya: separuh lulusan di atasnya, separuh di bawahnya. "
                                     "Area hijau adalah kisaran yang ditempuh separuh lulusan di bagian tengah. "
                                     "Mahasiswa di dalam area hijau berada dalam kisaran biasa; yang keluar perlu perhatian, walau belum tentu bermasalah.") or "IPK"
    off = mine[mine.status_registrasi.isin(["Cuti", "Tidak Daftar Ulang"])].semester_ke.tolist()

    def chart(ycol, acol_med, acol_lo, acol_hi, title, ytitle, yrange=None, hline=None):
        fig = go.Figure()
        if len(ac):
            fig.add_trace(go.Scatter(x=list(ac.semester_ke) + list(ac.semester_ke[::-1]), y=list(ac[acol_hi]) + list(ac[acol_lo][::-1]), fill="toself", mode="lines",
                                     fillcolor="rgba(15,118,110,.15)", line=dict(width=0), name="Kisaran lulusan tepat waktu", hoverinfo="skip"))
            fig.add_trace(go.Scatter(x=ac.semester_ke, y=ac[acol_med], mode="lines", name="Nilai tengah lulusan tepat waktu", line=dict(color=ui.GOOD, dash="dash", width=2), hovertemplate="%{y:.2f}<extra></extra>" if ycol == "ipk" else "%{y:.0f}<extra></extra>"))
        if ycol == "ipk" and len(cohort):   # rata-rata angkatan hanya di grafik IPK
            fig.add_trace(go.Scatter(x=cohort.index, y=cohort, mode="lines", name="Rata-rata angkatan", line=dict(color="#8A97A3", dash="dot", width=2), hovertemplate="%{y:.2f}<extra></extra>"))
        fig.add_trace(go.Scatter(x=ak.semester_ke, y=ak[ycol], mode="lines+markers", name=row.nama.split()[0], line=dict(color=ui.ACC, width=3), marker=dict(size=8),
                                 hovertemplate="Semester %{x}<br>" + ytitle + (" %{y:.2f}" if ycol == "ipk" else " %{y:.0f}") + "<extra></extra>"))
        for s in off:
            fig.add_vrect(x0=s - .4, x1=s + .4, fillcolor="rgba(180,68,14,.12)", line_width=0,
                          annotation_text="cuti atau tidak daftar ulang", annotation_position="bottom" if hline else "top", annotation_font_size=10)  # SKS: bawah, agar tidak menimpa garis 144
        if hline: fig.add_hline(y=hline, line_color=ui.MUT, line_dash="dot", annotation_text=f"syarat lulus {hline} SKS", annotation_position="bottom left")
        fig.update_layout(title=dict(text=title, font_size=14), height=340, margin=dict(l=0, r=0, t=40, b=0), xaxis=dict(title="Semester", dtick=1, range=[0.5, max(now, 8) + 0.5]),
                          yaxis=dict(title=ytitle, range=yrange), legend=dict(orientation="h", y=-0.22, entrywidth=0.5, entrywidthmode="fraction"), hovermode="x unified")
        return fig

    if view == "IPK":
        colR.plotly_chart(chart("ipk", "ipk_med", "ipk_p25", "ipk_p75", "IPK per Semester", "IPK", [1.5, 4.0]))
    else:
        colR.plotly_chart(chart("sks_kumulatif", "sks_med", "sks_p25", "sks_p75", "SKS Kumulatif per Semester", "SKS", None, 144))

    with colL:
        st.markdown("**Per Semester**")
        d2 = lambda v: "–" if pd.isna(v) else data.fmt(v, 2)
        ongoing = (mine.semester_ke == now) & mine.ips.isna() & (mine.status_registrasi == "Aktif")
        t = pd.DataFrame({"Semester": mine.semester_ke, "Tahun": mine.tahun_akademik.str.replace(r"/20(\d\d)$", r"/\1", regex=True) + " " + mine.term,
                          "Status": mine.status_registrasi.replace("Tidak Daftar Ulang", "Tidak daftar ulang").where(~ongoing, "Sedang berjalan"),
                          "SKS": [("–" if o else str(int(v))) for o, v in zip(ongoing, mine.sks_lulus_semester.fillna(0))],
                          "IP": mine.ips.map(d2), "IPK": mine.ipk.where(~ongoing).map(d2)})
        sm = st.column_config.TextColumn(width=40)
        st.dataframe(t, hide_index=True, width="stretch", column_config={"Semester": st.column_config.NumberColumn(width=64), "Tahun": st.column_config.TextColumn(width=96), "Status": st.column_config.TextColumn(width=104), "SKS": st.column_config.TextColumn(width=44, help="SKS yang lulus di semester itu"), "IP": sm, "IPK": sm})
