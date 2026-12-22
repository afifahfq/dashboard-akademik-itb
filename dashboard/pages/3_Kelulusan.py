"""Halaman 3 — Kelulusan (P2): aktual vs diharapkan, kohort, masa studi, profil masuk → hasil."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from lib import data, ui
from lib.data import fmt

ui.page("Kelulusan")
ui.sidebar_brand()
f = ui.sidebar_filters()
P = data.prodi()
lo, hi = f["lo"], f["hi"]
a, b = lo, min(hi, data.LENGKAP_MAX)

pr = data.prediksi()
pr = pr[pr.kode_prodi.isin(f["allowed"])]
S = data.studi()
S = S[S.kode_prodi.isin(f["allowed"])]
if f["jalur"]:
    pr, S = pr[pr.jalur == f["jalur"]], S[S.jalur == f["jalur"]]

st.caption("ITB › " + (f["fak"] or "Semua fakultas") + (f" › {P.set_index('kode_prodi').nama_prodi[f['prodi']]}" if f["prodi"] else ""))
st.title("Kelulusan")
st.markdown("Apakah mahasiswa lulus tepat waktu sesuai yang diharapkan dari profil masuknya?")

d = pr[(pr.angkatan >= a) & (pr.angkatan <= b)]
if d.empty:
    st.info(f"Belum ada angkatan lengkap pada rentang {lo}–{hi}. Angkatan lengkap terakhir adalah {data.LENGKAP_MAX}.")
    st.stop()
n, o, e = d.n.sum(), d.ontime.sum(), d.exp_sum.sum()
grad = S[(S.angkatan >= a) & (S.angkatan <= b) & S.masa_studi_semester.notna()]

c1, c2 = st.columns(2)
with c1.container(border=True):
    st.metric("Lulus tepat waktu", f"{fmt(100 * o / n, 2)}%",
              help="Tepat waktu = lulus ≤ 8 semester. Persen dari seluruh mahasiswa yang masuk. Diharapkan = rata-rata tepat waktu ITB untuk mahasiswa "
                   "dengan profil masuk yang sama (jalur masuk, akreditasi sekolah, beasiswa, dan asal daerah).")
    st.caption(f"Diharapkan {fmt(100 * e / n, 2)}%. {ui.idn(int(o))} dari {ui.idn(int(n))} mahasiswa lulus tepat waktu")
with c2.container(border=True):
    st.metric("Median masa studi lulusan", f"{fmt(grad.masa_studi_semester.median(), 0)} semester")
    st.caption(f"{ui.idn(len(grad))} lulusan")

left, right = st.columns(2)
# ---- aktual vs diharapkan (dot plot); klik titik untuk turun satu tingkat, sama seperti grafik selisih di Overview
with left.container(border=True):
    if f["prodi"]:   level, key, nm, title = "angk", "angkatan", d.angkatan.map(lambda x: f"Angkatan {x}"), "Aktual vs Diharapkan per Angkatan"
    elif f["fak"]:   level, key, nm, title = "prodi", "kode_prodi", d.nama_prodi, "Aktual vs Diharapkan per Prodi"
    else:            level, key, nm, title = "fak", "kode_fakultas", d.kode_fakultas, "Aktual vs Diharapkan per Fakultas"
    st.subheader(title)
    hint = {"fak": " Klik titik untuk melihat prodinya.", "prodi": " Klik titik untuk melihat per angkatan.", "angk": ""}[level]
    st.caption("Diharapkan = rata-rata tepat waktu ITB untuk mahasiswa dengan profil masuk yang sama (jalur masuk, akreditasi sekolah, beasiswa, dan asal daerah)." + hint)
    if level != "fak":     # jalan kembali satu tingkat tanpa lewat sidebar
        if st.button("← Kembali ke " + (f["fak"] if level == "angk" else "semua fakultas"), key="drill_back_kel"):
            st.session_state["_drill"] = (f["fak"], "") if level == "angk" else ("", "")
            st.rerun()
    g = d.assign(nm=nm).groupby([key, "nm"]).agg(n=("n", "sum"), o=("ontime", "sum"), e=("exp_sum", "sum")).reset_index()
    g["act"], g["exp"] = 100 * g.o / g.n, 100 * g.e / g.n
    g["gap"] = g.act - g.exp
    g = g.sort_values("gap", ascending=False)       # baris teratas = paling di bawah harapan
    g["lab"] = g.nm
    dd = ui.dp(list(g.exp) + list(g.act))
    fig = go.Figure()
    for r in g.itertuples():
        fig.add_shape(type="line", x0=r.exp, x1=r.act, y0=r.lab, y1=r.lab, line=dict(color=ui.BAD if r.gap < 0 else ui.ACC, width=3))
    fig.add_trace(go.Scatter(x=g.exp, y=g.lab, mode="markers", name="Diharapkan", marker=dict(size=10, color="white", line=dict(color=ui.MUT, width=2)),
                             hovertemplate=f"diharapkan %{{x:.{dd}f}}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=g.act, y=g.lab, mode="markers", name="Aktual", marker=dict(size=11, color=ui.ACC, opacity=[1 if v >= 30 else .4 for v in g.n]),
                             hovertemplate=f"aktual %{{x:.{dd}f}}%<extra></extra>"))
    for nm_, cl in [("Di bawah harapan", ui.BAD), ("Di atas harapan", ui.ACC)]:     # entri legenda untuk warna garis
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name=nm_, line=dict(color=cl, width=3), hoverinfo="skip"))
    ui.side_col(fig, g.lab, [ui.idn(n) for n in g.n], "n")
    v = list(g.exp) + list(g.act)
    # sumbu x di-zoom ke rentang data (dot plot dibaca dari posisi, bukan panjang)
    fig.update_layout(height=max(320, 28 * len(g) + 120), margin=dict(l=0, r=60, t=70, b=0),
                      xaxis=dict(ticksuffix="%", range=[max(0, np.floor(min(v)) - 3), min(100, np.ceil(max(v)) + 3)]),
                      yaxis=dict(automargin=True, type="category"), legend=dict(orientation="h", y=1.04, yanchor="bottom"))
    ev = st.plotly_chart(fig, on_select="rerun" if level != "angk" else "ignore", selection_mode="points",
                         key=f"dot_{level}_{f['fak']}_{f['prodi']}_{lo}_{f['jalur']}")
    if level != "angk" and ev and ev.selection.points:
        k = g.set_index("lab")[key].get(ev.selection.points[0].get("y"))
        if k is not None:
            st.session_state["_drill"] = (k, "") if level == "fak" else (f["fak"], k)
            st.rerun()
    with st.expander("Bagaimana angka diharapkan dihitung?"):
        pa = pd.read_csv(data.DER / "profil_acuan.csv")
        ex = lambda j, ak: pa[(pa.jalur == j) & (pa.akreditasi_sekolah == ak) & (pa.penerima_beasiswa == "Tidak") & ~pa.is_3T].persen_tepat_waktu.iloc[0] * 100
        st.markdown("1. Setiap mahasiswa punya **profil masuk** dari empat hal: jalur masuk, akreditasi sekolah, beasiswa, dan asal daerah (3T atau bukan).\n"
                    f"2. Untuk tiap profil dihitung persen mahasiswa ITB yang lulus tepat waktu (angkatan 2015 sampai {data.LENGKAP_MAX}). "
                    f"Misalnya SNBT, sekolah akreditasi A, tanpa beasiswa, bukan 3T: {fmt(ex('SNBT', 'A'))}%. "
                    f"Mandiri, sekolah akreditasi C, tanpa beasiswa, bukan 3T: {fmt(ex('Mandiri', 'C'))}%.\n"
                    "3. Angka diharapkan sebuah kelompok adalah rata-rata angka profil seluruh mahasiswanya. "
                    "Kelompok yang mahasiswanya banyak dari profil berpeluang tinggi akan punya angka diharapkan yang tinggi juga.\n"
                    "4. Selisih = aktual dikurangi diharapkan. Negatif berarti yang lulus tepat waktu lebih sedikit dari yang wajar untuk mahasiswa dengan profil seperti itu.")
        w = g.iloc[-1]       # kelompok paling di bawah harapan sebagai contoh
        st.markdown(f"Contoh: **{w.lab}** diharapkan {fmt(w.exp)}%, aktualnya {fmt(w.act)}%, jadi selisihnya {fmt(w.gap)} poin.")

# ---- heatmap kohort
with right.container(border=True):
    st.subheader("Persen yang Sudah Lulus sampai Semester ke-")
    st.caption("Sel kosong berarti semester itu belum berjalan.")
    K = S[(S.angkatan >= lo) & (S.angkatan <= hi)]
    rows, txt = [], []
    for ang, gk in K.groupby("angkatan"):
        done = min(12, 2 * (2026 - ang))
        cnt = [(gk.masa_studi_semester <= s).sum() for s in range(6, 13)]
        rows.append([100 * c / len(gk) if s <= done else np.nan for s, c in zip(range(6, 13), cnt)])
        txt.append([f"{ui.idn(int(c))} dari {ui.idn(len(gk))}" for c in cnt])
        if done < 6: rows.pop(); txt.pop()
    ang_ok = [x for x in sorted(K.angkatan.unique()) if 2 * (2026 - x) >= 6]
    if rows:
        z = np.array(rows)
        fig = go.Figure(go.Heatmap(z=z, x=[f"Sem {s}" for s in range(6, 13)], y=[str(x) for x in ang_ok], colorscale=[[0, "#EAF1F6"], [1, ui.ACC]], zmin=0, zmax=100,
                                   hoverongaps=False, customdata=txt,
                                   hovertemplate="%{z:.2f}%<br>%{customdata} mahasiswa<extra></extra>", colorbar=dict(ticksuffix="%", thickness=10)))
        fig.update_layout(height=max(320, 28 * len(ang_ok) + 80), margin=dict(l=0, r=10, t=10, b=0), yaxis=dict(autorange="reversed", type="category"))
        st.plotly_chart(fig)
    else:
        st.info("Belum ada angkatan dengan ≥ 6 semester pada rentang ini.")

# ---- profil masuk: menjelaskan dari mana angka diharapkan
with st.container(border=True):
    st.subheader("Lulus Tepat Waktu menurut Profil Masuk")
    st.caption("Gunakan filter di sidebar untuk melihat angkatan, fakultas, prodi, atau jalur masuk tertentu.")
    C = S[(S.angkatan >= a) & (S.angkatan <= b)].assign(ot=lambda x: x.masa_studi_semester <= 8)
    avg = 100 * C.ot.mean()
    cols = st.columns(4)
    for col, (title, c) in zip(cols, [("Jalur Masuk", "jalur"), ("Akreditasi Sekolah", "akreditasi_sekolah"), ("Beasiswa", "penerima_beasiswa"), ("Asal Daerah", "is3T_s")]):
        h = C.groupby(c).ot.agg(["mean", "size"]).query("size >= 30")
        if c == "akreditasi_sekolah": h = h.reindex([k for k in ["A", "B", "C", "Belum"] if k in h.index])
        with col:
            st.markdown(f"**{title}**")
            if h.empty: st.caption("n terlalu kecil"); continue
            # persen di tengah batang, jumlah mahasiswa (n) di hover
            fig = go.Figure(go.Bar(x=100 * h["mean"], y=list(h.index.astype(str)), orientation="h", marker_color=[ui.ACC if v >= avg else ui.BAD for v in 100 * h["mean"]],
                                   text=[fmt(v) + "%" for v in 100 * h["mean"]], textposition="inside", insidetextanchor="middle", textfont=dict(color="white", size=12),
                                   customdata=[ui.idn(int(x)) for x in h["size"]], hovertemplate="%{customdata} mahasiswa<extra></extra>"))
            ui.ref_line(fig, avg, f"rata-rata {fmt(avg)}%")
            fig.update_layout(height=40 * len(h) + 100, margin=dict(l=0, r=10, t=20, b=40), xaxis=dict(range=[0, 100], ticksuffix="%"), yaxis=dict(automargin=True, autorange="reversed"))
            st.plotly_chart(fig)

# ---- data registrasi per semester (prodi dan jalur ikut filter; angkatan belum lengkap ikut)
M_ = data.mahasiswa()[["nim", "angkatan", "kode_prodi", "jalur", "penerima_beasiswa", "akreditasi_sekolah", "is_3T"]]
M_ = M_[M_.kode_prodi.isin(f["allowed"]) & M_.angkatan.between(lo, hi)]
if f["jalur"]: M_ = M_[M_.jalur == f["jalur"]]
Rg = data.registrasi().merge(M_, on="nim")
Rg["term_"] = Rg.tahun_akademik + " " + Rg.term
Rg = Rg[Rg.term_ >= "2015"]

# ---- penanda semester bermasalah (pandemi): bagian garis pada rentang ini diberi warna lain
COV = ["2020/2021 Ganjil", "2020/2021 Genap", "2021/2022 Ganjil"]
def mark_cov(fig, x, y, color, single, flag=None):
    """Tandai semester bermasalah pada satu seri. Mengembalikan True bila ada yang ditandai."""
    k = [i for i, v in enumerate(x) if (v in COV if flag is None else v in flag)]
    if not k: return False
    kw = dict(line=dict(color=ui.BAD, width=3), marker=dict(size=8, color=ui.BAD)) if single else dict(marker=dict(size=11, color=color, line=dict(color=ui.BAD, width=2.5)))
    fig.add_trace(go.Scatter(x=[x[i] for i in k], y=[y[i] for i in k], mode="lines+markers" if single else "markers", showlegend=False, hoverinfo="skip", **kw))
    return True

def legend_cov(fig, single):
    """Satu entri legenda "Semester bermasalah": garis merah (satu seri) atau cincin merah (banyak seri)."""
    kw = dict(mode="lines+markers", line=dict(color=ui.BAD, width=3), marker=dict(size=8, color=ui.BAD)) if single else dict(mode="markers", marker=dict(size=11, color="white", line=dict(color=ui.BAD, width=2.5)))
    fig.add_trace(go.Scatter(x=[None], y=[None], name="Semester bermasalah", hoverinfo="skip", **kw))

# ---- di akhir: kondisi selama studi (IP, cuti dan tidak daftar ulang)
with st.container(border=True):
    st.subheader("Kondisi selama Studi")
    # tombol pilihan, bukan st.tabs: tab Streamlit kembali ke tab pertama setiap kali kontrol di dalamnya diubah
    view = st.segmented_control("Tampilkan", ["IP rata-rata", "Cuti dan tidak daftar ulang"], default="IP rata-rata",
                                key="kel_view", label_visibility="collapsed") or "IP rata-rata"
    if view == "IP rata-rata":
        xi = st.segmented_control("Sumbu x", ["Semester kalender", "Semester ke-"], default="Semester kalender", key="ip_x") or "Semester kalender"
        Q = Rg if xi == "Semester kalender" else Rg[Rg.semester_ke <= 8]
        Q = Q.assign(x=Q.term_ if xi == "Semester kalender" else "Sem " + Q.semester_ke.astype(str))
        g = Q.groupby("x").agg(n=("nim", "size"), ips=("ips", "mean")).reset_index().sort_values("x")
        fig = go.Figure(go.Scatter(x=g.x, y=g.ips, mode="lines+markers", name="IP rata-rata", line=dict(color=ui.ACC), customdata=[ui.idn(v) for v in g.n],
                                   hovertemplate="%{x}<br>IP %{y:.2f}<br>%{customdata} mahasiswa<extra></extra>"))
        # semester ke-: merah hanya bila IP turun dari semester sebelumnya (kenaikan = wajar)
        fl = None if xi == "Semester kalender" else [x for x, a, b in zip(g.x[1:], g.ips[1:], g.ips[:-1]) if a < b - .05]
        if mark_cov(fig, list(g.x), list(g.ips), ui.ACC, True, fl): legend_cov(fig, True)
        fig.update_layout(height=300, margin=dict(l=0, r=10, t=30, b=0), yaxis=dict(title="IP"), legend=dict(orientation="h", y=1.15),
                          xaxis=dict(tickangle=-45 if xi == "Semester kalender" else 0, type="category"))
        st.plotly_chart(fig)
    else:
        k1, k2, k3 = st.columns(3)
        xm = k1.segmented_control("Sumbu x", ["Semester kalender", "Semester ke-"], default="Semester kalender", key="ret_x") or "Semester kalender"
        sm = k2.segmented_control("Status", ["Cuti", "Tidak daftar ulang"], default="Cuti", key="ret_s") or "Cuti"
        DM = {"Semua": None, "Beasiswa": "penerima_beasiswa", "Jalur masuk": "jalur", "Akreditasi sekolah": "akreditasi_sekolah", "Asal daerah": "is_3T"}
        dm = k3.selectbox("Bandingkan menurut", list(DM), key="ret_d")
        H = Rg.copy()
        if xm == "Semester ke-": H = H[H.semester_ke <= 8]
        H["x"] = H.term_ if xm == "Semester kalender" else "Sem " + H.semester_ke.astype(str)
        H["hit"] = H.status_registrasi == ("Cuti" if sm == "Cuti" else "Tidak Daftar Ulang")
        col = DM[dm]
        H["seg"] = "Semua mahasiswa" if col is None else H[col].map({True: "3T", False: "non-3T"}) if col == "is_3T" else H[col].astype(str)
        h = H.groupby(["seg", "x"]).agg(n=("nim", "size"), v=("hit", "mean")).reset_index()
        sz = h.groupby("seg").n.sum()
        allv = H.groupby("x").hit.mean()
        PAL = [ui.ACC, "#D9A441", "#6D4CAA", "#8A97A3"]   # tanpa merah/hijau: warna itu bermakna buruk/baik
        fig = go.Figure(); marked = False
        for j, sg in enumerate([s for s in sz.sort_values(ascending=False).index if sz[s] >= 300]):
            z = h[h.seg == sg].sort_values("x")
            fig.add_trace(go.Scatter(x=z.x, y=100 * z.v, name=sg, mode="lines+markers", line=dict(color=PAL[j % 4]), customdata=[ui.idn(v) for v in z.n],
                                     hovertemplate=f"{sg}: %{{y:.2f}}%<br>%{{customdata}} registrasi<extra></extra>"))
            # semester ke-: merah bila nilai >= 1,5 kali semester sebelumnya, atau >= 1,5 kali seluruh mahasiswa pada semester yang sama (selisih minimal 1 poin)
            zv = list(z.v)
            fl = None if xm == "Semester kalender" else [x for i, (x, v) in enumerate(zip(z.x, zv))
                                                          if (v >= 1.5 * allv[x] and v - allv[x] >= .01) or (i > 0 and v >= 1.5 * zv[i - 1] and v - zv[i - 1] >= .01)]
            marked = mark_cov(fig, list(z.x), list(100 * z.v), PAL[j % 4], len(sz) == 1, fl) or marked
        if marked: legend_cov(fig, len(sz) == 1)
        fig.update_layout(height=340, margin=dict(l=0, r=10, t=10, b=0), yaxis=dict(ticksuffix="%", rangemode="tozero"), xaxis=dict(type="category", tickangle=-45 if xm == "Semester kalender" else 0),
                          legend=dict(orientation="h", y=1.12))
        st.plotly_chart(fig)
