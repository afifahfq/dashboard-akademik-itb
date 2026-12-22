"""Halaman 2 — Penerimaan (P1): alur pendaftar → diterima → daftar ulang, tren yield, yield per unit × angkatan, yield per segmen."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from lib import data, ui
from lib.data import fmt

ui.page("Penerimaan")
ui.sidebar_brand()
f = ui.sidebar_filters()
P = data.prodi()
lo, hi = f["lo"], f["hi"]
unit = P.set_index("kode_prodi").kode_unit[f["prodi"]] if f["prodi"] else None

F0 = data.funnel()
F = F0[F0.tahun.between(lo, hi)]
F = F[F.kode_unit == unit] if unit else F[F.kode_fakultas == f["fak"]] if f["fak"] else F
if f["jalur"]: F = F[F.jalur == f["jalur"]]

st.caption("ITB › " + (f["fak"] or "Semua fakultas") + (f" › unit {unit}" if unit else ""))
st.title("Penerimaan")
st.markdown("Berapa calon yang diterima benar-benar mendaftar ulang, dan unit penerimaan mana yang rendah atau menurun?")
if unit: st.caption(f"Filter prodi dibaca sebagai unit {unit}.")
if F.empty:
    st.info("Tidak ada data pada filter ini."); st.stop()

n_p, n_a, n_d = F.pendaftar.sum(), F.diterima.sum(), F.daftar_ulang.sum()
c1, c2, c3 = st.columns(3)
for c, (t, v, h, cap) in zip([c1, c2, c3], [
        ("Pendaftar", f"{n_p:,}".replace(",", "."), None, f"rata-rata {n_p / F.tahun.nunique():,.0f} per angkatan".replace(",", ".")),
        ("Diterima", f"{n_a:,}".replace(",", "."), None, f"{fmt(100 * n_a / n_p, 2)}% dari pendaftar"),
        ("Yield", f"{fmt(100 * n_d / n_a, 2)}%", "Daftar ulang ÷ diterima", f"{n_d:,} mendaftar ulang".replace(",", "."))]):
    with c.container(border=True):
        st.metric(t, v, help=h)
        if cap: st.caption(cap)

left, right = st.columns(2)
# ---- funnel (sankey)
with left.container(border=True):
    st.subheader("Alur Pendaftar sampai Daftar Ulang")
    J = F.groupby("jalur")[["pendaftar", "diterima", "daftar_ulang"]].sum().reindex([j for j in data.JALUR if j in F.jalur.unique()])
    jl = list(J.index); nj = len(jl)
    labels = jl + ["Diterima", "Tidak diterima", "Daftar ulang", "Tidak daftar ulang"]
    src, tgt, val = [], [], []
    for i, j in enumerate(jl):
        src += [i, i]; tgt += [nj, nj + 1]; val += [J.diterima[j], J.pendaftar[j] - J.diterima[j]]
    src += [nj, nj]; tgt += [nj + 2, nj + 3]; val += [J.daftar_ulang.sum(), J.diterima.sum() - J.daftar_ulang.sum()]
    col = [ui.ACC] * nj + [ui.ACC, "#B8C2CC", ui.ACC, ui.BAD]
    fig = go.Figure(go.Sankey(textfont=dict(color="#000000", size=13),
                              node=dict(label=labels, color=col, pad=18, thickness=16, hovertemplate="%{label}<br>%{value:,.0f} orang<extra></extra>"),
                              link=dict(source=src, target=tgt, value=val, color="rgba(120,140,160,.25)",
                                        hovertemplate="%{source.label} → %{target.label}<br>%{value:,.0f} orang<extra></extra>")))
    fig.update_layout(height=340, margin=dict(l=0, r=0, t=10, b=30))      # margin bawah: label simpul kecil di dasar tidak terpotong
    st.plotly_chart(fig)

# ---- tren yield per angkatan (satu garis; jumlah orang di hover)
with right.container(border=True):
    st.subheader("Tren Yield per Angkatan")
    if not (unit or f["fak"] or f["jalur"]):
        st.caption("Pilih fakultas, prodi, atau jalur masuk di sidebar untuk membandingkannya dengan seluruh ITB.")
    T = F.groupby("tahun")[["pendaftar", "diterima", "daftar_ulang"]].sum()
    yt = 100 * T.daftar_ulang / T.diterima
    fig = go.Figure()
    lines = [yt]
    if unit or f["fak"] or f["jalur"]:      # pembanding ITB bila filter aktif
        TI = F0[F0.tahun.between(lo, hi)].groupby("tahun")[["diterima", "daftar_ulang"]].sum()
        yi = 100 * TI.daftar_ulang / TI.diterima; lines.append(yi)
        fig.add_scatter(x=yi.index.astype(str), y=yi, name="ITB", mode="lines", line=dict(color="#8A97A3", width=2, dash="dash"),
                        hovertemplate="ITB %{y:.2f}%<extra></extra>")
    cd = [[ui.idn(int(a)), ui.idn(int(b)), ui.idn(int(c))] for a, b, c in zip(T.pendaftar, T.diterima, T.daftar_ulang)]
    fig.add_scatter(x=T.index.astype(str), y=yt, name=", ".join(x for x in [f"Unit {unit}" if unit else f["fak"], f["jalur"]] if x) if len(lines) > 1 else "Yield", mode="lines+markers", line=dict(color=ui.INK, width=3),
                    customdata=cd, hovertemplate="Angkatan %{x}<br>yield %{y:.2f}%<br>%{customdata[2]} dari %{customdata[1]} diterima mendaftar ulang<br>%{customdata[0]} pendaftar<extra></extra>")
    allv = pd.concat(lines)
    # sumbu y di-zoom ke rentang data (grafik garis tidak harus mulai dari 0)
    fig.update_layout(height=340, margin=dict(l=0, r=10, t=10, b=0), showlegend=len(lines) > 1, legend=dict(orientation="h", y=1.1),
                      yaxis=dict(range=[max(0, np.floor(allv.min()) - 2), min(100, np.ceil(allv.max()) + 1)], ticksuffix="%"), xaxis=dict(type="category"))
    st.plotly_chart(fig)

left, right = st.columns(2)
ys = data.yield_seg()
ys = ys[ys.kode_unit == unit] if unit else ys[ys.kode_fakultas == f["fak"]] if f["fak"] else ys
if f["jalur"]: ys = ys[ys.jalur == f["jalur"]]
# ---- yield per unit x angkatan (heatmap): unit yang rendah dan yang menurun terlihat sekaligus
with left.container(border=True):
    st.subheader("Yield per Unit Penerimaan")
    avg = 100 * n_d / n_a
    st.caption("Per angkatan. Diurutkan dengan yield terendah di atas.")
    A = ys[(ys.dim == "all") & ys.tahun.between(lo, hi)].groupby(["kode_unit", "tahun"])[["diterima", "daftar_ulang"]].sum()
    A["y"] = 100 * A.daftar_ulang / A.diterima
    A.loc[A.diterima < 30, "y"] = np.nan                       # sel dengan < 30 diterima tidak diwarnai
    Z = A.y.unstack()
    tot = A.groupby(level=0)[["diterima", "daftar_ulang"]].sum()
    order = (tot.daftar_ulang / tot.diterima).sort_values().index          # yield keseluruhan terendah di atas
    Z = Z.loc[order]
    # skala dari nilai terendah sampai tertinggi yang ada (maks. 100%); putih tepat di rata-rata
    zmin = float(np.floor(np.nanmin(Z.values))) if Z.notna().any().any() else avg - 1
    zmax = min(100.0, float(np.ceil(np.nanmax(Z.values)))) if Z.notna().any().any() else avg + 1
    zmin, zmax = min(zmin, avg - .5), max(zmax, min(100.0, avg + .5))
    # kedua ujung sama pekat: merah penuh di nilai terendah, biru penuh di nilai tertinggi, putih di rata-rata
    mid = (avg - zmin) / (zmax - zmin)
    cs = [[0, ui.BAD], [mid, "#F4F4F4"], [1, ui.ACC]]
    fig = go.Figure(go.Heatmap(z=Z.values, x=[str(c) for c in Z.columns], y=list(Z.index), zmin=zmin, zmax=zmax,
                               colorscale=cs, xgap=2, ygap=2, hoverongaps=False,
                               hovertemplate="%{y}, angkatan %{x}<br>yield %{z:.2f}%<extra></extra>",
                               colorbar=dict(orientation="h", y=-0.18, thickness=10, ticksuffix="%", len=.8)))
    ui.side_col(fig, list(Z.index), [ui.idn(n) for n in tot.diterima.loc[order]], "n")
    fig.update_layout(height=max(280, 26 * len(Z) + 130), margin=dict(l=0, r=60, t=30, b=10),
                      yaxis=dict(autorange="reversed", type="category"), xaxis=dict(type="category"))
    st.plotly_chart(fig)

# ---- yield per segmen (pilihan jenis segmen; menggantikan grafik asal daerah)
with right.container(border=True):
    st.subheader("Yield per Segmen")
    st.caption("Diurutkan dengan yield terendah di atas. Yield = daftar ulang ÷ diterima.")
    pil = st.pills("Segmen yang dibandingkan", ui.SEG_DIMS, selection_mode="multi", default=["Daerah 3T", "Jalur × akreditasi"], key="seg_dims_pen", help=ui.SEG_HELP)
    ui.segmen_yield(ys, (lo, hi), pil, f["jalur"])
