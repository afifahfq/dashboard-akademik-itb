"""Filter global (sidebar), gaya, dan fungsi bersama."""
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st
from lib import data

ACC, BAD, GOOD, MUT, INK = "#1F5F8B", "#B4440E", "#0F766E", "#556270", "#14202B"
YEARS = list(range(2015, 2026))
KEYS = ["f_lo", "f_hi", "f_fak", "f_prodi", "f_jalur", "dosen_id"]


def side_col(fig, ys, vals, head, x=1.02):
    """Kolom angka di kanan batang (sejajar sumbu y), pengganti angka di label/hover."""
    for y, v in zip(ys, vals):
        fig.add_annotation(xref="paper", x=x, yref="y", y=y, text=str(v), showarrow=False, xanchor="left", font=dict(size=12, color="#5B6773"))
    fig.add_annotation(xref="paper", x=x, yref="paper", y=1.0, text=f"<b>{head}</b>", showarrow=False, xanchor="left", yanchor="bottom", font=dict(size=12, color="#5B6773"))


def ref_line(fig, x, text):
    """Garis acuan vertikal + labelnya di bawah sumbu x (perlu margin bawah ~40)."""
    fig.add_vline(x=x, line_color=INK, line_width=2)
    fig.add_annotation(x=x, xref="x", y=0, yref="paper", yshift=-24, text=f"<b>{text}</b>", showarrow=False, yanchor="top", font=dict(size=12, color=INK))


def dp(vals, base=2):
    """Jumlah desimal untuk label: 2, atau 3 bila semua nilai di chart mirip sekali (rentang < 0,5)."""
    v = [float(x) for x in vals if x == x]
    return base + 1 if v and max(v) - min(v) < 0.5 else base


def pct(v, d=2):
    return f"{v:.{d}f}".replace(".", ",") + "%"


def vs_avg_bars(fig, x, y, avg, hover, text=None, cd=None, base=None):
    """Batang horizontal berwarna menurut posisi terhadap rata-rata, dengan legenda; urutan y dipertahankan.
    text: label di batang (opsional); cd: customdata untuk hover (opsional); base: titik awal batang bila sumbu dipotong."""
    x, y = list(x), list(y)
    for name, color, keep in [("Di bawah rata-rata", BAD, lambda v: v < avg), ("Di atas rata-rata", ACC, lambda v: v >= avg)]:
        i = [k for k, v in enumerate(x) if keep(v)]
        fig.add_bar(x=[x[k] - (base or 0) for k in i], y=[y[k] for k in i], base=base, orientation="h", name=name, marker_color=color, hovertemplate=hover,
                    text=[text[k] for k in i] if text else None, textposition="auto", insidetextanchor="middle", textfont=dict(size=12),
                    customdata=[cd[k] for k in i] if cd else None)
    fig.update_yaxes(categoryorder="array", categoryarray=y)
    fig.update_layout(legend=dict(orientation="h", x=0, y=1.0, yanchor="bottom"))


def idn(n):
    return f"{n:,}".replace(",", ".")


def page(title, icon=None):
    st.set_page_config(page_title=f"{title} - Dashboard Akademik", page_icon=icon, layout="wide")
    st.markdown("""<style>
    .block-container{padding-top:4rem;max-width:1400px}
    h1{letter-spacing:-.02em}
    .modebar{display:none !important}
    [data-testid="stHeaderActionElements"]{display:none !important}   /* ikon tautan di samping judul */
    .sankey .node-label{text-shadow:none !important}
    /* kartu KPI (baris kolom berisi st.metric): tingginya disamakan */
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) > div[data-testid="stColumn"] > div[data-testid="stVerticalBlock"] > div[data-testid="stLayoutWrapper"]{flex:1}
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) > div[data-testid="stColumn"] > div[data-testid="stVerticalBlock"] > div[data-testid="stLayoutWrapper"] > div[data-testid="stVerticalBlock"]{height:100%}
    div[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums}
    </style>""", unsafe_allow_html=True)
    pio.templates["streamlit"].layout.separators = ",."   # semua grafik: koma desimal, titik ribuan
    st.session_state.setdefault("f_lo", YEARS[0]); st.session_state.setdefault("f_hi", YEARS[-1])
    # pertahankan pilihan filter antar halaman (widget yang tidak ditampilkan akan dilupakan Streamlit)
    for k in KEYS:
        if k in st.session_state:
            st.session_state[k] = st.session_state[k]
    drill = st.session_state.pop("_drill", None)       # drill-down dari klik grafik (diterapkan sebelum widget dibuat)
    if drill:
        st.session_state.f_fak, st.session_state.f_prodi = drill


_LOGO = ("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='240' height='32'>"
         "<text x='0' y='23' font-family='Source Sans Pro,Helvetica,Arial,sans-serif' font-size='21' font-weight='700' fill='%23262730'>Dashboard Akademik</text></svg>")


def sidebar_brand():
    st.logo(_LOGO, size="large")      # judul di atas menu halaman bawaan Streamlit


def sidebar_foot():
    """Catatan data tepat di bawah filter, dipisah garis."""
    with st.sidebar:
        st.divider()
        st.markdown(":red-badge[DATA SINTETIS]")
        st.caption(f"Data per {data.SNAPSHOT}, Semester {data.SEMESTER}")


def sidebar_filters():
    """Filter global untuk tampilan Pimpinan. Mengembalikan dict."""
    P = data.prodi()
    with st.sidebar:
        st.markdown("**FILTER GLOBAL**")
        st.markdown("Angkatan")
        c1, c2 = st.columns(2)
        lo = c1.selectbox("Angkatan awal", YEARS, key="f_lo", label_visibility="collapsed")
        hi = c2.selectbox("Angkatan akhir", YEARS, key="f_hi", label_visibility="collapsed")
        if lo > hi:
            st.warning("Angkatan awal melebihi akhir; keduanya ditukar.")
            lo, hi = hi, lo
        fak, pr = unit_select()
        jal = st.selectbox("Jalur masuk", [""] + data.JALUR, key="f_jalur", format_func=lambda k: k or "Semua")
    sidebar_foot()
    allowed = P[((P.kode_fakultas == fak) | (fak == "")) & ((P.kode_prodi == pr) | (pr == ""))].kode_prodi
    return dict(lo=lo, hi=hi, fak=fak, prodi=pr, jalur=jal, allowed=set(allowed))


def unit_select():
    """Pilihan Fakultas dan Program studi (dipanggil di dalam sidebar). Mengembalikan (fak, prodi)."""
    P, F = data.prodi(), data.fakultas()
    fak = st.selectbox("Fakultas / Sekolah", [""] + F.kode_fakultas.tolist(), key="f_fak",
                       format_func=lambda k: "Semua" if not k else f"{k}: {F.set_index('kode_fakultas').nama_fakultas[k]}")
    opts = P[(P.kode_fakultas == fak) | (fak == "")]
    if st.session_state.get("f_prodi", "") not in [""] + opts.kode_prodi.tolist():
        st.session_state.f_prodi = ""
    pr = st.selectbox("Program studi", [""] + opts.kode_prodi.tolist(), key="f_prodi",
                      format_func=lambda k: "Semua" if not k else P.set_index("kode_prodi").nama_prodi[k])
    return (P.set_index("kode_prodi").kode_fakultas[pr] if pr else fak), pr


def role_toggle():
    return st.segmented_control("Saya melihat sebagai", ["Pimpinan", "Dosen / Tendik"], default="Pimpinan", key="role",
                                label_visibility="collapsed") or "Pimpinan"


SEG_DIMS = ["Akreditasi sekolah", "Beasiswa", "Daerah 3T", "Wilayah", "Jalur masuk", "Jalur × akreditasi"]
SEG_HELP = "Tiap jenis membagi mahasiswa dengan cara berbeda, jadi segmen dari jenis berbeda saling tumpang tindih."


def segmen_yield(ys, R, dims, jalur):
    """Batang yield per segmen (terendah di atas) dengan garis rata-rata. ys = yield_segmen yang sudah difilter unit/fakultas/jalur."""
    def yld(dim="all", cat=None, j=None):
        d = ys[ys.tahun.between(*R) & (ys.dim == dim)]
        if cat is not None: d = d[d.cat == cat]
        if j is not None: d = d[d.jalur == j]
        return d.diterima.sum(), d.daftar_ulang.sum()
    n_all, du_all = yld()
    avg = 100 * du_all / n_all if n_all else 0
    segs = []
    def add(name, t):
        if t[0] >= 30: segs.append((name, 100 * t[1] / t[0], t[0]))
    if "Akreditasi sekolah" in dims:
        for c in ["A", "B", "C", "Belum"]:
            add("Sekolah belum terakreditasi" if c == "Belum" else f"Sekolah akreditasi {c}", yld("akreditasi", c))
    if "Beasiswa" in dims:
        for c, n in [("Tidak", "Tanpa beasiswa"), ("KIP-K", "Penerima KIP-K"), ("Beasiswa ITB", "Penerima Beasiswa ITB"), ("Beasiswa lain", "Penerima beasiswa lain")]:
            add(n, yld("beasiswa", c))
    if "Daerah 3T" in dims:
        for c, n in [("3T", "Asal daerah 3T"), ("non-3T", "Asal daerah non-3T")]:
            add(n, yld("t3", c))
    if "Wilayah" in dims:
        for w in sorted(ys[ys.dim == "wilayah"].cat.unique()):
            add(f"Asal {w}", yld("wilayah", w))
    if "Jalur masuk" in dims and not jalur:
        for j in data.JALUR: add(f"Jalur {j}", yld("all", None, j))
    if "Jalur × akreditasi" in dims:
        for j in ([jalur] if jalur else data.JALUR):
            for c in ["A", "B", "C"]: add(f"{j}, akreditasi {c}", yld("akreditasi", c, j))
    if not dims:
        st.info("Pilih minimal satu jenis segmen."); return
    if not segs:
        st.info(f"Belum ada segmen dengan ≥ 30 mahasiswa diterima (total diterima pada filter ini: {n_all}). Perlebar rentang angkatan atau kurangi filter."); return
    segs = sorted(segs, key=lambda s: s[1])[::-1]          # terendah di atas
    names, vals = [s[0] for s in segs], [s[1] for s in segs]
    fig = go.Figure()
    lo, hi = max(0, int(min(vals)) - 2), min(100, int(max(vals)) + 2)
    # persen di tengah batang, jumlah diterima di hover; batang mulai dari awal sumbu yang terlihat agar labelnya tampak
    vs_avg_bars(fig, vals, names, avg, "%{customdata} diterima<extra></extra>", text=[pct(v) for v in vals], cd=[idn(s[2]) for s in segs], base=lo)
    ref_line(fig, avg, f"rata-rata {data.fmt(avg)}%")
    # sumbu sengaja dipotong (2 poin di luar nilai terendah/tertinggi) agar beda beberapa poin terlihat
    fig.update_layout(height=max(260, 30 * len(segs) + 110), margin=dict(l=0, r=10, t=40, b=40),
                      xaxis=dict(range=[lo, hi], ticksuffix="%"), yaxis=dict(automargin=True, type="category"))
    st.plotly_chart(fig)
