"""Halaman 1 — Overview (pimpinan). Jalankan:  streamlit run dashboard/Overview.py"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from lib import data, ui
from lib.data import fmt

ui.page("Overview")
ui.sidebar_brand()
P = data.prodi()
pname = P.set_index("kode_prodi").nama_prodi


# ---------------------------------------------------------------- Pimpinan
def pimpinan():
    f = ui.sidebar_filters()
    ys, pr = data.yield_seg(), data.prediksi()
    unit = P.set_index("kode_prodi").kode_unit[f["prodi"]] if f["prodi"] else None
    ys = ys[ys.kode_unit == unit] if unit else ys[ys.kode_fakultas == f["fak"]] if f["fak"] else ys   # yield: tingkat unit penerimaan
    pr = pr[pr.kode_prodi.isin(f["allowed"])]
    if f["jalur"]:
        ys, pr = ys[ys.jalur == f["jalur"]], pr[pr.jalur == f["jalur"]]
    lo, hi = f["lo"], f["hi"]

    # breadcrumb
    fak_name = P.set_index("kode_fakultas").nama_fakultas.get(f["fak"]) if f["fak"] else None
    crumb = "ITB › " + (f["fak"] if f["fak"] else "Semua fakultas") + (f" › {pname[f['prodi']]}" if f["prodi"] else "")
    st.caption(crumb)
    st.title("Gambaran Umum Institusi")
    st.markdown("Bagaimana kondisi penerimaan dan kelulusan secara umum, dan bagian mana yang perlu ditindaklanjuti?")

    def yld(year, dim="all", cat=None, jalur=None):
        d = ys[(ys.tahun.between(*year) if isinstance(year, tuple) else ys.tahun == year) & (ys.dim == dim)]
        if cat is not None: d = d[d.cat == cat]
        if jalur is not None: d = d[d.jalur == jalur]
        return d.diterima.sum(), d.daftar_ulang.sum()

    def pct(year):
        d, u = yld(year)
        return 100 * u / d if d else None

    def grad(year):
        d = pr[pr.angkatan == year]
        n = d.n.sum()
        if not n: return None, None, None
        return 100 * d.ontime.sum() / n, 100 * d.exp_sum.sum() / n, 100 * (d.ontime.sum() - d.exp_sum.sum()) / n

    if not yld((lo, hi))[0]:
        st.info("Tidak ada mahasiswa diterima pada filter ini." + (" Jalur Mandiri (SM-ITB) baru dibuka sejak 2019." if f["jalur"] == "Mandiri" and lo < 2019 else ""))
        return

    def delta(a, b, yr):
        return None if a is None or b is None else f"{fmt(a - b, 2)} poin dari {yr}"

    gy = min(hi, data.LENGKAP_MAX)
    y_now, y_prev = pct(hi), pct(hi - 1) if hi > 2015 else None
    g_now, g_prev = grad(gy), grad(gy - 1) if gy > 2015 else (None, None, None)

    c1, c2 = st.columns(2)
    with c1.container(border=True):
        st.metric(f"Yield angkatan {hi}", f"{fmt(y_now)}%",
                  delta(y_now, y_prev, hi - 1), help="Daftar ulang ÷ diterima")
        dd, uu = yld(hi); st.caption(f"{uu:,} dari {dd:,} diterima mendaftar ulang".replace(",", "."))
    with c2.container(border=True):
        st.metric(f"Lulus tepat waktu angkatan {gy}", f"{fmt(g_now[0])}%",
                  delta(g_now[0], g_prev[0], gy - 1), help="Lulus ≤ 8 semester dari seluruh yang masuk. Diharapkan = rata-rata tepat waktu ITB untuk mahasiswa dengan profil masuk yang sama (jalur masuk, akreditasi sekolah, beasiswa, dan asal daerah).")
        dg = pr[pr.angkatan == gy]
        st.caption(f"Diharapkan {fmt(g_now[1])}%. {ui.idn(int(dg.ontime.sum()))} dari {ui.idn(int(dg.n.sum()))} mahasiswa lulus tepat waktu")

    left, right = st.columns(2)
    # ---- segmen (tetap: 3T dan jalur x akreditasi; versi dengan pilihan segmen ada di halaman Penerimaan)
    with left.container(border=True):
        st.subheader("Segmen dengan Yield Terendah")
        st.caption("Menurut asal daerah dan jalur masuk dengan akreditasi sekolah. Diurutkan dengan yield terendah di atas. Yield = daftar ulang ÷ diterima."
                   + (f" Dihitung di unit penerimaan {unit}." if unit else ""))
        ui.segmen_yield(ys, (lo, hi), ["Daerah 3T", "Jalur × akreditasi"], f["jalur"])
        st.page_link("pages/2_Penerimaan.py", label="Detail di halaman Penerimaan →")
    # ---- selisih kelulusan (drill)
    with right.container(border=True):
        a, b = lo, min(hi, data.LENGKAP_MAX)
        d = pr[(pr.angkatan >= a) & (pr.angkatan <= b)]
        if f["prodi"]:   level, key, name, title = "angk", "angkatan", d.angkatan.map(lambda x: f"Angkatan {x}"), "Selisih Kelulusan per Angkatan"
        elif f["fak"]:   level, key, name, title = "prodi", "kode_prodi", d.nama_prodi, "Selisih Kelulusan Terlebar per Prodi"
        else:            level, key, name, title = "fak", "kode_fakultas", d.kode_fakultas, "Selisih Kelulusan Terlebar per Fakultas"
        st.subheader(title)
        hint = {"fak": " Klik batang untuk melihat prodinya.", "prodi": " Klik batang untuk melihat per angkatan.", "angk": ""}[level]
        st.caption("Aktual − diharapkan (poin %)." + hint)
        if level != "fak":     # jalan kembali satu tingkat tanpa lewat sidebar
            if st.button("← Kembali ke " + (f["fak"] if level == "angk" else "semua fakultas"), key="drill_back"):
                st.session_state["_drill"] = (f["fak"], "") if level == "angk" else ("", "")
                st.rerun()
        g = d.assign(nm=name).groupby([key, "nm"]).agg(n=("n", "sum"), o=("ontime", "sum"), e=("exp_sum", "sum")).reset_index()
        g["gap"] = 100 * (g.o - g.e) / g.n
        top = g.sort_values("gap", ascending=False)      # tampilkan SEMUA fakultas/prodi/angkatan pada level ini
        if len(top):
            # selisih (poin) di batang, jumlah mahasiswa di hover
            fig = go.Figure(go.Bar(x=top.gap, y=top.nm, orientation="h", marker_color=[ui.BAD if v < 0 else ui.ACC for v in top.gap],
                                   text=[("+" if v > 0 else "−" if v < 0 else "") + fmt(abs(v)) for v in top.gap], textposition="auto", insidetextanchor="middle", textfont=dict(size=12),
                                   customdata=[ui.idn(int(n)) for n in top.n], hovertemplate="%{customdata} mahasiswa<extra></extra>"))
            m = max(5, -(-top.gap.abs().max() // 5) * 5)
            fig.update_layout(height=max(300, 34 * len(top) + 50), margin=dict(l=0, r=10, t=20, b=0), showlegend=False,
                              xaxis=dict(range=[-m, m], ticksuffix=" poin", zeroline=True, zerolinecolor="#8A97A3"), yaxis=dict(automargin=True))
            ev = st.plotly_chart(fig, on_select="rerun" if level != "angk" else "ignore",
                                 selection_mode="points", key=f"gap_{level}_{f['fak']}_{f['prodi']}_{lo}_{f['jalur']}")
            if level != "angk" and ev and ev.selection.points:
                k = top.iloc[ev.selection.points[0]["point_index"]][key]
                st.session_state["_drill"] = (k, "") if level == "fak" else (f["fak"], k)
                st.rerun()
        else:
            st.info("Belum ada angkatan lengkap pada rentang ini.")
        st.page_link("pages/3_Kelulusan.py", label="Detail di halaman Kelulusan →")



pimpinan()
