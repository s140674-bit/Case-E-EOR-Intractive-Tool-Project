import base64
from pathlib import Path
from io import BytesIO

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ============================================================
# CASE E EOR ENGINEERING TOOL | PNGE5212
# ============================================================

st.set_page_config(
    page_title="Case E | EOR Engineering Tool",
    page_icon="🛢️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Visual theme ----------
st.markdown("""
<style>
:root { --navy:#12304A; --teal:#087E8B; --gold:#D49A32; --pale:#F2F6F8; }
.block-container {padding-top:1.5rem; padding-bottom:2.5rem; max-width:1450px;}
.hero {background:linear-gradient(115deg,#102C46 0%,#14566A 65%,#0A7D83 100%);
       padding:2rem 2.2rem; border-radius:18px; color:white; margin-bottom:1.2rem;}
.hero h1 {color:white; margin:0 0 .35rem 0; font-size:2.25rem;}
.hero p {color:#E8F2F5; margin:.2rem 0; font-size:1.02rem;}
.kicker {text-transform:uppercase; letter-spacing:.12em; font-size:.76rem; font-weight:700; color:#F3C66A;}
.section-card {background:#F2F6F8; border-left:5px solid #087E8B; padding:1rem 1.2rem;
               border-radius:10px; margin:.55rem 0 1rem 0;}
.mindmap {background:linear-gradient(145deg,#F7FAFC,#EAF2F5); border:1px solid #D5E1E7;
          border-radius:18px; padding:18px; margin:.5rem 0 1rem 0;}
.node {display:block; text-align:center; padding:14px 10px; border-radius:12px; font-weight:700;
       text-decoration:none !important; color:#12304A !important; background:white; border:1px solid #B9CCD5;
       box-shadow:0 3px 10px rgba(18,48,74,.08); min-height:62px;}
.node:hover {border:2px solid #087E8B; background:#EAF7F7;}
.node-main {background:#12304A; color:white !important; border:2px solid #D49A32; font-size:1.05rem;}
.link-label {font-size:.78rem; color:#426171; text-align:center; font-weight:600; padding:5px 2px;}
.small-note {color:#536B78; font-size:.88rem;}
.good {background:#E8F5EE; border-left:4px solid #258653; padding:.8rem 1rem; border-radius:8px;}
.warn {background:#FFF6E5; border-left:4px solid #D49A32; padding:.8rem 1rem; border-radius:8px;}
.bad {background:#FCECEC; border-left:4px solid #B94141; padding:.8rem 1rem; border-radius:8px;}
[data-testid="stMetric"] {background:#F5F8FA; border:1px solid #DFE8ED; padding:12px 14px; border-radius:12px;}
hr {border-color:#DCE6EB;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <div class="kicker">PNGE5212 · Secondary and Enhanced Oil Recovery · Individual Bonus Project</div>
  <h1>🛢️ Case E — EOR Engineering Tool</h1>
  <p>Oil inventory · Mobility control · Injection-pressure screening · Capillary trapping</p>
  <p><b>Purpose:</b> connect course concepts, manual calculations and an editable computational model.</p>
</div>
""", unsafe_allow_html=True)

# ============================================================
# DECLARED CASE DATA AND INPUTS
# ============================================================

# Fixed data supplied for Case E / common project data.
VP = 100_000.0             # reservoir m3
SOI = 0.70                 # fraction
SOR = 0.25                 # fraction in contacted region
BO = 1.20                  # reservoir m3 / stock-tank m3
MU_W = 1.0                 # cP
KRW_END = 0.30             # behind-front endpoint
KRO_END = 0.80             # ahead-front endpoint
SW_LOCAL = 0.50            # local saturation
KRW_LOCAL = 0.10            # at Sw*=0.50
KRO_LOCAL = 0.30            # at Sw*=0.50
DP_REF = 0.50              # MPa
MU_REF = 1.0               # cP
K_REF = 100.0              # mD
Q_REF = 100.0              # reservoir m3/day
DP_LIMIT = 4.0             # MPa
TRIAL_MUS = [1.0, 2.0, 4.0, 6.0, 8.0, 10.0]

st.sidebar.markdown("## Case E — Editable Inputs")
st.sidebar.caption("Change the live inputs below. All dependent calculations and plots recalculate automatically.")
mu_o = st.sidebar.number_input("Oil viscosity, μo (cP)", min_value=0.01, max_value=500.0, value=14.0, step=0.5)
k = st.sidebar.number_input("Permeability, k (mD)", min_value=0.01, max_value=100000.0, value=120.0, step=5.0)
q = st.sidebar.number_input("Injection rate, q (reservoir m³/day)", min_value=0.01, max_value=100000.0, value=100.0, step=5.0)
ev = st.sidebar.number_input("Contacted fraction, Ev (fraction)", min_value=0.0, max_value=1.0, value=0.65, step=0.01, format="%.2f")
mu_inj = st.sidebar.number_input("Selected injectant viscosity, μinj (cP)", min_value=0.01, max_value=500.0, value=6.0, step=0.5)
f_sigma = st.sidebar.number_input("IFT multiplier, fσ = σnew / σinitial", min_value=0.001, max_value=1000.0, value=1.0, step=0.05, format="%.3f")

with st.sidebar.expander("Fixed Case E data and model assumptions", expanded=False):
    st.markdown(f"""
    | Fixed parameter | Value |
    |---|---:|
    | Pore volume, Vp | {VP:,.0f} reservoir m³ |
    | Initial oil saturation, Soi | {SOI:.2f} |
    | Residual oil saturation, Sor | {SOR:.2f} |
    | Oil FVF, Bo | {BO:.2f} reservoir / ST m³ |
    | Water viscosity, μw | {MU_W:.1f} cP |
    | Endpoint krw / kro | {KRW_END:.2f} / {KRO_END:.2f} |
    | Local Sw* | {SW_LOCAL:.2f} |
    | Local krw* / kro* | {KRW_LOCAL:.2f} / {KRO_LOCAL:.2f} |
    | Reference Δpref | {DP_REF:.2f} MPa |
    | Reference μref / kref / qref | {MU_REF:.1f} cP / {K_REF:.0f} mD / {Q_REF:.0f} m³/day |
    | Segment pressure limit | {DP_LIMIT:.1f} MPa |
    """)
    st.caption("Assumptions: viscosity screening holds relative permeabilities, IFT, wettability and Sor fixed. The pressure model applies only to the specified aqueous-filled segment. Local fractional flow neglects gravity and capillary-pressure gradients.")

# ============================================================
# VALIDATION AND CALCULATION FUNCTIONS
# ============================================================

def validate_inputs(oil_viscosity, permeability, rate, contacted_fraction, injectant_viscosity, ift_multiplier):
    """Return a clear validation message, or None when inputs are valid."""
    if oil_viscosity <= 0:
        return "Oil viscosity μo must be greater than zero."
    if permeability <= 0:
        return "Permeability k must be greater than zero."
    if rate <= 0:
        return "Injection rate q must be greater than zero."
    if injectant_viscosity <= 0:
        return "Injectant viscosity μinj must be greater than zero."
    if ift_multiplier <= 0:
        return "IFT multiplier fσ must be greater than zero."
    if not 0.0 <= contacted_fraction <= 1.0:
        return "Contacted fraction Ev must lie between 0 and 1, inclusive."
    return None


validation_message = validate_inputs(mu_o, k, q, ev, mu_inj, f_sigma)
if validation_message:
    st.error("Invalid input: " + validation_message)
    st.stop()


def oil_inventory(Ev):
    voi = VP * SOI
    produced_res = VP * Ev * (SOI - SOR)
    residual_contacted = VP * Ev * SOR
    bypassed_uncontacted = VP * (1.0 - Ev) * SOI
    remaining = residual_contacted + bypassed_uncontacted
    stock_tank = produced_res / BO
    ed = (SOI - SOR) / SOI
    overall = Ev * ed
    closure = produced_res + residual_contacted + bypassed_uncontacted
    return {
        "initial": voi, "produced": produced_res,
        "contacted_residual": residual_contacted,
        "uncontacted": bypassed_uncontacted, "remaining": remaining,
        "stock_tank": stock_tank, "ED": ed, "E": overall,
        "closure": closure, "closure_error": voi - closure,
    }


def mobility_ratio(mu_inj_value, oil_viscosity=mu_o):
    return (KRW_END * oil_viscosity) / (KRO_END * mu_inj_value)


def local_fractional_flow(mu_aq):
    lam_w = KRW_LOCAL / mu_aq
    lam_o = KRO_LOCAL / mu_o
    return lam_w / (lam_w + lam_o)


def pressure_drop(mu_inj_value, permeability=k, rate=q):
    return DP_REF * (mu_inj_value / MU_REF) * (K_REF / permeability) * (rate / Q_REF)


def viscosity_bounds(oil_viscosity=mu_o, permeability=k, rate=q):
    lower = KRW_END * oil_viscosity / KRO_END
    coeff = (DP_REF / MU_REF) * (K_REF / permeability) * (rate / Q_REF)
    upper = DP_LIMIT / coeff
    return lower, upper


def trial_table(oil_viscosity=mu_o, permeability=k, rate=q):
    rows = []
    for m in TRIAL_MUS:
        M = mobility_ratio(m, oil_viscosity)
        dp = pressure_drop(m, permeability, rate)
        rows.append({
            "μinj (cP)": m,
            "Endpoint M": M,
            "Local fw": local_fractional_flow(m),
            "Δp (MPa)": dp,
            "M ≤ 1": "Pass" if M <= 1.0 + 1e-10 else "Fail",
            "Δp ≤ 4 MPa": "Pass" if dp <= DP_LIMIT + 1e-10 else "Fail",
            "Overall": "Feasible" if M <= 1.0 + 1e-10 and dp <= DP_LIMIT + 1e-10 else "Not feasible",
        })
    return pd.DataFrame(rows)


inv = oil_inventory(ev)
mu_min, mu_max = viscosity_bounds()
continuous_feasible = mu_min <= mu_max + 1e-10
M_selected = mobility_ratio(mu_inj)
fw_selected = local_fractional_flow(mu_inj)
fw_water = local_fractional_flow(MU_W)
dp_selected = pressure_drop(mu_inj)
pressure_margin = DP_LIMIT - dp_selected
trials = trial_table()
feasible_trials = trials[trials["Overall"] == "Feasible"]

# Baseline/current recommendation: lowest feasible value in the specified six-value grid.
selected_trial = float(feasible_trials["μinj (cP)"].min()) if not feasible_trials.empty else None

# ============================================================
# NAVIGATION
# ============================================================

tabs = st.tabs([
    "🧭 Concept Map", "🛢️ Oil Inventory", "〰️ Mobility & fw",
    "📈 Injection Pressure", "💧 Capillary Trapping", "🧪 Sensitivity",
    "✓ Verification", "📘 Learning Record", "✍️ Manual Calculations",
    "📄 Engineering Summary", "ℹ️ Run Guide"
])

# ============================================================
# TAB 1 — CLICKABLE CONCEPT MAP + EXPLANATIONS + CLAIMS
# ============================================================

with tabs[0]:
    st.header("EOR Concept Map and Course Connections")
    st.write("Select a topic in the map to jump to its explanation. Each topic links its physical meaning, governing equation, variables, assumptions, manual-work location and computational result.")

    st.markdown("""
    <div class="mindmap">
      <div style="text-align:center; margin-bottom:12px;">
        <a class="node node-main" href="#eor-core">CASE E · EOR SCREENING QUESTION</a>
        <div class="link-label">Which oil remains, and which μinj satisfies M ≤ 1 and Δp ≤ 4.0 MPa?</div>
      </div>
      <div style="text-align:center;color:#087E8B;font-size:1.35rem;font-weight:800;">↓ Connects four physical modules ↓</div>
      <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:10px;">
        <a class="node" href="#oil-topic">🛢️ OIL INVENTORY & RECOVERY<br><small>Ev · ED · E · remaining oil</small></a>
        <a class="node" href="#mobility-topic">〰️ MOBILITY & FRACTIONAL FLOW<br><small>Endpoint M · local fw</small></a>
        <a class="node" href="#pressure-topic">📈 INJECTION PRESSURE<br><small>Darcy scaling · Δp limit</small></a>
        <a class="node" href="#capillary-topic">💧 CAPILLARY TRAPPING<br><small>IFT · capillary-pressure scale</small></a>
      </div>
      <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:12px;">
        <div class="link-label">Mobility control may improve displacement stability, but does not calculate Ev.</div>
        <div class="link-label">The M lower bound and pressure upper bound define the feasible viscosity window.</div>
        <div class="link-label">Sweep/contact controls bypassed oil; displacement controls oil left in contacted pores.</div>
        <div class="link-label">Lower IFT reduces capillary-pressure scale; it does not by itself quantify Sor or recovery.</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div id="eor-core"></div>', unsafe_allow_html=True)
    st.subheader("The central engineering question")
    st.markdown(f"""<div class="section-card"><b>Current editable inputs:</b> μo = {mu_o:.2f} cP · k = {k:.2f} mD · q = {q:.2f} reservoir m³/day · Ev = {ev:.2f} · selected μinj = {mu_inj:.2f} cP · fσ = {f_sigma:.3f}.<br><b>Screening criteria:</b> endpoint M ≤ 1 and segment Δp ≤ {DP_LIMIT:.1f} MPa.</div>""", unsafe_allow_html=True)

    st.markdown('<div id="oil-topic"></div>', unsafe_allow_html=True)
    with st.expander("1 · Oil inventory and recovery — open explanation", expanded=True):
        st.markdown("**Physical question:** how much oil has been produced, how much remains in contacted pores, and how much remains in uncontacted pores?")
        st.latex(r"V_{oi}=V_p S_{oi}")
        st.latex(r"V_{op}=V_p E_v(S_{oi}-S_{or})")
        st.latex(r"V_{or,c}=V_p E_v S_{or}\qquad V_{ou}=V_p(1-E_v)S_{oi}")
        st.markdown("**Variables:** Vp = reservoir pore volume (reservoir m³); Soi = initial oil saturation; Sor = residual oil saturation in contacted pores; Ev = contacted fraction; Vop = produced oil at reservoir conditions; Vor,c = contacted residual oil; Vou = oil in uncontacted pores.")
        st.markdown("**Efficiencies:** `ED = (Soi − Sor)/Soi` is displacement efficiency in contacted pores; `E = Ev × ED` is overall recovery. Ev is contacted pore-volume fraction, not a recovery percentage.")
        st.markdown(f"**Current result:** produced oil = {inv['produced']:,.0f} reservoir m³; contacted residual = {inv['contacted_residual']:,.0f} reservoir m³; uncontacted oil = {inv['uncontacted']:,.0f} reservoir m³; overall recovery = {inv['E']*100:.2f}%.")
        st.markdown("**Assumption:** uncontacted pores retain Soi; contacted pores have reached Sor at this snapshot. **Manual work:** handwritten PDF, pages 1–2. **Computational view:** Oil Inventory tab.")

    st.markdown('<div id="mobility-topic"></div>', unsafe_allow_html=True)
    with st.expander("2 · Mobility and local fractional flow — open explanation"):
        st.markdown("**Physical question:** is the displacing phase sufficiently mobile relative to oil at the stated endpoint states, and what fraction of local flow is water at Sw*?")
        st.latex(r"M=\frac{\lambda_{w,\,behind}}{\lambda_{o,\,ahead}}=\frac{k_{rw,end}/\mu_{inj}}{k_{ro,end}/\mu_o}=\frac{k_{rw,end}\,\mu_o}{k_{ro,end}\,\mu_{inj}}")
        st.latex(r"f_w(S_w^*)=\frac{k_{rw}^*/\mu_{aq}}{k_{rw}^*/\mu_{aq}+k_{ro}^*/\mu_o}")
        st.markdown("**Variables:** krw,end = 0.30 behind the front; kro,end = 0.80 ahead of the front; krw* = 0.10 and kro* = 0.30 at the same local saturation Sw* = 0.50; μaq is the aqueous/injectant viscosity (cP); μo is oil viscosity (cP). Both M and fw are dimensionless.")
        st.markdown("**Important distinction:** endpoint M uses two different endpoint states (behind-front aqueous and ahead-front oil). Local fw uses the two relative permeabilities at one shared local saturation Sw* = 0.50. They are not interchangeable. For fw, gravity and capillary-pressure gradients are neglected.")
        st.markdown(f"**Current result:** M = {M_selected:.4f}; local fw = {fw_selected:.4f}; water baseline fw = {fw_water:.4f}; continuous mobility lower bound = {mu_min:.3f} cP. **Manual work:** pages 2–4. **Computational view:** Mobility & fw tab.")

    st.markdown('<div id="pressure-topic"></div>', unsafe_allow_html=True)
    with st.expander("3 · Injection pressure and feasible viscosity — open explanation"):
        st.markdown("**Physical question:** does the injectant viscosity meet the segment pressure limit, and what viscosity interval satisfies both constraints?")
        st.latex(r"\Delta p=\Delta p_{ref}\left(\frac{\mu_{inj}}{\mu_{ref}}\right)\left(\frac{k_{ref}}{k}\right)\left(\frac{q}{q_{ref}}\right)")
        st.latex(r"\mu_{inj,min}=\frac{k_{rw,end}\mu_o}{k_{ro,end}}\qquad \mu_{inj,max}=\frac{\Delta p_{max}}{(\Delta p_{ref}/\mu_{ref})(k_{ref}/k)(q/q_{ref})}")
        st.markdown("**Variables and units:** Δp and Δpref in MPa; μinj and μref in cP; k and kref in mD; q and qref in reservoir m³/day. The reference values are 0.50 MPa, 1.0 cP, 100 mD and 100 reservoir m³/day.")
        st.markdown("**Interpretation:** increasing μinj decreases M but increases Δp at fixed k and q. The M criterion creates a lower viscosity bound; the pressure limit creates an upper bound. The pressure equation models only the specified already aqueous-filled injection segment, not whole-reservoir pressure, BHP or fracture pressure.")
        st.markdown(f"**Current result:** μinj range = {mu_min:.3f}–{mu_max:.3f} cP; selected input Δp = {dp_selected:.3f} MPa; pressure margin = {pressure_margin:.3f} MPa. **Manual work:** pages 5–6. **Computational view:** Injection Pressure tab.")

    st.markdown('<div id="capillary-topic"></div>', unsafe_allow_html=True)
    with st.expander("4 · Capillary trapping — open explanation"):
        st.markdown("**Physical question:** how does an IFT multiplier change the capillary-pressure scale when throat radius and contact angle are fixed?")
        st.latex(r"P_c=\frac{2\sigma\cos\theta}{r}\qquad \frac{P_{c,new}}{P_{c,initial}}=\frac{\sigma_{new}}{\sigma_{initial}}=f_\sigma")
        st.markdown("**Variables:** Pc = capillary pressure; σ = interfacial tension; θ = contact angle; r = pore-throat radius; fσ = σnew/σinitial. With fixed θ and r, the pressure-scale ratio equals fσ.")
        st.markdown(f"**Current result:** capillary-pressure ratio = {f_sigma:.3f}; scale reduction = {(1-f_sigma)*100:.1f}%. This module does not predict Sor, Ev or incremental recovery. **Manual work:** page 7 and IFT sensitivity on page 8. **Computational view:** Capillary Trapping tab.")

    st.divider()
    st.subheader("Labelled scientific links — with Case E evidence")
    links = [
        ("1 · Mobility → Pressure", "At fixed k and q, raising μinj lowers M but raises Δp. At 6 cP, M = 0.875 and Δp = 2.50 MPa; at 12 cP, M = 0.4375 and Δp = 5.00 MPa. This creates the feasible-viscosity trade-off.", "Mobility-ratio course notes, PDF pp. 4–5; pressure model and doubled-viscosity check."),
        ("2 · Contacted fraction → Oil inventory", "Increasing Ev transfers pore volume from the uncontacted category to the contacted category. At Ev = 1, bypassed oil becomes zero; contacted residual oil remains.", "Macroscopic displacement-efficiency notes, PDF pp. 5–10; full-contact verification."),
        ("3 · Capillary scale → Trapped oil interpretation", "Reducing fσ to 0.10 reduces the capillary-pressure scale to 10% of its initial value. It does not establish a 90% reduction in Sor or a recovery increment.", "Miscible displacement course material, PDF pp. 5–6; capillary calculation."),
        ("4 · Mobility bound + pressure bound → feasible window", f"M ≤ 1 requires μinj ≥ {mu_min:.2f} cP, while Δp ≤ 4 MPa requires μinj ≤ {mu_max:.2f} cP for the current inputs. Their intersection determines feasibility.", "Mobility-ratio notes and calibrated pressure scaling; current tool outputs."),
    ]
    for title, body, evidence in links:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(body)
            st.caption("Evidence: " + evidence)

    st.divider()
    st.subheader("Three engineering claims — correction and counterexample")
    claims = [
        ("Claim 1", "If endpoint M is 0.8, local water fractional flow is 0.8 and reservoir recovery is 80%.", "Incorrect: M, local fw and overall recovery describe different quantities. M compares endpoint mobilities; fw uses local kr values at Sw* = 0.50; overall recovery is E = Ev × ED. In Case E at 6 cP, M = 0.875, local fw = 0.4375 and overall recovery = 41.79%.", "Mobility-ratio notes, PDF pp. 4–5; Macroscopic displacement-efficiency notes, PDF p. 5."),
        ("Claim 2", "At fixed injection rate, doubling injectant viscosity halves the segment pressure drop.", "Incorrect: the specified Darcy scaling gives Δp ∝ μinj at fixed k and q. At Case E conditions, 6 cP gives 2.50 MPa; doubling to 12 cP gives 5.00 MPa, which exceeds the 4.0 MPa segment limit.", "Mobility-ratio course material, PDF pp. 10–13; calibrated pressure-scaling equation and doubled-viscosity verification."),
        ("Claim 3", "Using polymer automatically reduces Sor by 30%, so we can claim 30 percentage points of extra recovery.", "Unsupported: increasing aqueous viscosity may improve mobility control, but this model holds Sor fixed and does not calculate a new Ev or Sor. Even fσ = 0.10 establishes only a capillary-pressure scale ratio of 0.10; it does not quantify Sor or incremental recovery.", "Macroscopic displacement-efficiency notes, PDF pp. 5–10; Miscible displacement course material, PDF pp. 5–6."),
    ]
    for tag, claim, correction, ref in claims:
        with st.expander(f"{tag} — {claim}"):
            st.markdown("**Correction:** " + correction)
            st.caption("Course/application reference: " + ref)

    st.divider()
    st.subheader("Four course references and how they are applied")
    refs = [
        ("1 · Macroscopic_Displacement_Efficiency_V5.pdf — PDF pp. 5–16, 19 and 79", "The displacement-efficiency material distinguishes contacted/swept volume from displacement within contacted pores. It is applied here by separating Ev, ED and E, and by partitioning remaining oil into contacted residual and bypassed/uncontacted categories. Case E gives 16,250 reservoir m³ contacted residual oil and 24,500 reservoir m³ uncontacted oil."),
        ("2 · Displacement_in_Linear_Systems_4_Page_Study_Sheet.pdf — PDF pp. 1–4", "The linear-displacement study sheet is used as a compact reference for the relationship between phase mobility, fractional flow and displacement behaviour in a linear system. It supports the explanation that mobility and fractional flow are related but are evaluated from the stated relative-permeability and viscosity states; the tool keeps endpoint M separate from local fw."),
        ("3 · 4- Concept of Mobility Ratio_V03.pdf — PDF pp. 4–5 and 10–13", "The mobility-ratio material supports the endpoint mobility comparison and the physical effect of changing aqueous viscosity on the displacement front. It is applied in M = (krw,end μo)/(kro,end μinj), the lower viscosity bound, and the mobility-pressure trade-off demonstrated by the 6-to-12 cP check."),
        ("4 · 7- Miscible Displacement Processes_V4.pdf — PDF pp. 5–6", "The capillary/miscibility material illustrates how lowering interfacial tension lowers capillary pressure when pore-throat radius and contact angle are fixed. It is applied only as Pc,new/Pc,initial = fσ; the tool does not convert this ratio into a Sor or recovery prediction."),
    ]
    for title, explanation in refs:
        with st.expander(title):
            st.write(explanation)
    st.caption("Page references are PDF viewer page numbers. Confirm them against the exact course PDFs in the final submission package.")

# ============================================================
# TAB 2 — OIL INVENTORY
# ============================================================

with tabs[1]:
    st.header("Oil Inventory and Recovery")
    st.write("The snapshot partitions initial oil into produced oil, residual oil in contacted pores and oil in uncontacted pores.")
    c = st.columns(4)
    c[0].metric("Initial oil", f"{inv['initial']:,.0f} m³")
    c[1].metric("Produced oil", f"{inv['produced']:,.0f} m³")
    c[2].metric("Total remaining", f"{inv['remaining']:,.0f} m³")
    c[3].metric("Overall recovery", f"{inv['E']*100:.2f}%")
    st.latex(r"V_{oi}=V_pS_{oi}\quad ;\quad V_{op}=V_pE_v(S_{oi}-S_{or})")
    st.latex(r"V_{or,c}=V_pE_vS_{or}\quad ;\quad V_{ou}=V_p(1-E_v)S_{oi}\quad ;\quad V_{or,total}=V_{or,c}+V_{ou}")
    st.latex(r"N_p=\frac{V_{op}}{B_o}\quad ;\quad E_D=\frac{S_{oi}-S_{or}}{S_{oi}}\quad ;\quad E=E_vE_D")
    with st.expander("Show numerical substitutions for the current inputs"):
        st.write(f"Initial oil: Voi = {VP:,.0f} × {SOI:.2f} = {inv['initial']:,.0f} reservoir m³")
        st.write(f"Produced oil: Vop = {VP:,.0f} × {ev:.2f} × ({SOI:.2f} − {SOR:.2f}) = {inv['produced']:,.0f} reservoir m³")
        st.write(f"Contacted residual: Vor,c = {VP:,.0f} × {ev:.2f} × {SOR:.2f} = {inv['contacted_residual']:,.0f} reservoir m³")
        st.write(f"Uncontacted oil: Vou = {VP:,.0f} × (1 − {ev:.2f}) × {SOI:.2f} = {inv['uncontacted']:,.0f} reservoir m³")
        st.write(f"Stock-tank production: Np = {inv['produced']:,.0f} / {BO:.2f} = {inv['stock_tank']:,.0f} ST m³")
        st.write(f"ED = ({SOI:.2f} − {SOR:.2f}) / {SOI:.2f} = {inv['ED']*100:.2f}%; E = {ev:.2f} × {inv['ED']:.5f} = {inv['E']*100:.2f}%")
    inventory_df = pd.DataFrame([
        ["Initial oil", inv["initial"], "reservoir m³"],
        ["Produced oil", inv["produced"], "reservoir m³"],
        ["Residual oil in contacted pores", inv["contacted_residual"], "reservoir m³"],
        ["Oil in uncontacted pores (bypassed)", inv["uncontacted"], "reservoir m³"],
        ["Total remaining oil", inv["remaining"], "reservoir m³"],
        ["Produced stock-tank oil, Np", inv["stock_tank"], "ST m³"],
        ["Displacement efficiency, ED", inv["ED"]*100, "%"],
        ["Overall recovery, E", inv["E"]*100, "%"],
    ], columns=["Quantity", "Calculated value", "Unit"])
    st.dataframe(inventory_df, use_container_width=True, hide_index=True)
    if abs(inv["closure_error"]) < 1e-7:
        st.markdown(f'<div class="good"><b>Oil-balance closure PASS</b><br>{inv["initial"]:,.0f} = {inv["produced"]:,.0f} + {inv["contacted_residual"]:,.0f} + {inv["uncontacted"]:,.0f} reservoir m³. Closure error = {inv["closure_error"]:.3g} m³.</div>', unsafe_allow_html=True)
    else:
        st.error(f"Oil balance does not close. Error = {inv['closure_error']:.6g} m³.")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Residual oil in contacted pores**")
        st.write("Oil remains after displacement in the region that has been contacted by the displacing fluid.")
    with col2:
        st.markdown("**Oil in uncontacted pores**")
        st.write("Oil in bypassed pore volume; under the stated snapshot assumption, it retains the initial oil saturation Soi.")
    fig_oil = go.Figure(go.Bar(x=["Produced", "Contacted residual", "Uncontacted"], y=[inv["produced"], inv["contacted_residual"], inv["uncontacted"]], text=[f"{inv['produced']:,.0f}", f"{inv['contacted_residual']:,.0f}", f"{inv['uncontacted']:,.0f}"], textposition="outside", marker_color=["#087E8B", "#D49A32", "#54758A"]))
    fig_oil.update_layout(title="Initial oil allocation (reservoir conditions)", yaxis_title="Oil volume (reservoir m³)", xaxis_title="Oil category", showlegend=False, height=380, margin=dict(t=60,b=30))
    st.plotly_chart(fig_oil, use_container_width=True)

# ============================================================
# TAB 3 — MOBILITY AND LOCAL FRACTIONAL FLOW
# ============================================================

with tabs[2]:
    st.header("Mobility Ratio and Local Fractional Flow")
    st.latex(r"M=\frac{k_{rw,end}\mu_o}{k_{ro,end}\mu_{inj}}=\frac{0.30\times\mu_o}{0.80\times\mu_{inj}}")
    st.latex(r"f_w(S_w^*)=\frac{k_{rw}^*/\mu_{aq}}{k_{rw}^*/\mu_{aq}+k_{ro}^*/\mu_o}\quad\text{at }S_w^*=0.50")
    a, b, c = st.columns(3)
    a.metric("Selected endpoint M", f"{M_selected:.4f}", "Pass" if M_selected <= 1 else "Fail", delta_color="normal" if M_selected <= 1 else "inverse")
    b.metric("Local fw at selected μinj", f"{fw_selected:.4f}")
    c.metric("Local fw for water (1 cP)", f"{fw_water:.4f}")
    st.markdown(f"**Continuous mobility lower bound:** `μinj ≥ {mu_min:.3f} cP` for M ≤ 1.")
    with st.expander("Show full local fractional-flow substitutions"):
        st.write(f"Water baseline (μw = 1 cP): fw = (0.10/1.00) / [(0.10/1.00) + (0.30/14.00)] = {fw_water:.4f}.")
        st.write(f"Selected input (μinj = {mu_inj:.2f} cP): fw = (0.10/{mu_inj:.2f}) / [(0.10/{mu_inj:.2f}) + (0.30/{mu_o:.2f})] = {fw_selected:.4f}.")
        st.write(f"Endpoint lower bound: μinj,min = (0.30 × {mu_o:.2f}) / 0.80 = {mu_min:.3f} cP.")
    st.caption("Endpoint M uses krw,end = 0.30 behind the front and kro,end = 0.80 ahead of the front. Local fw uses krw* = 0.10 and kro* = 0.30 at the same Sw* = 0.50. Do not mix the endpoint and local relative-permeability values.")
    st.subheader("Six prescribed viscosity trials")
    st.dataframe(trials, use_container_width=True, hide_index=True)
    st.markdown("**Interpretation:** M ≤ 1 meets the project's endpoint mobility screen. It does not mean fw = M, nor does it mean the overall recovery equals either value.")

# ============================================================
# TAB 4 — PRESSURE AND FEASIBILITY; TWO SEPARATE GRAPHS
# ============================================================

with tabs[3]:
    st.header("Injection Pressure and Feasible Viscosity")
    st.latex(r"\Delta p=\Delta p_{ref}\left(\frac{\mu_{inj}}{\mu_{ref}}\right)\left(\frac{k_{ref}}{k}\right)\left(\frac{q}{q_{ref}}\right)")
    st.latex(r"\mu_{inj,max}=\frac{\Delta p_{max}}{(\Delta p_{ref}/\mu_{ref})(k_{ref}/k)(q/q_{ref})}")
    if continuous_feasible:
        st.markdown(f'<div class="good"><b>Continuous feasible interval:</b> {mu_min:.3f} ≤ μinj ≤ {mu_max:.3f} cP.</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="bad"><b>No continuous feasible interval.</b> Mobility requires μinj ≥ {mu_min:.3f} cP, but pressure requires μinj ≤ {mu_max:.3f} cP.</div>', unsafe_allow_html=True)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Selected input μinj", f"{mu_inj:.2f} cP")
    m2.metric("Selected M", f"{M_selected:.4f}", "Pass" if M_selected <= 1 else "Fail")
    m3.metric("Selected Δp", f"{dp_selected:.3f} MPa", "Pass" if dp_selected <= DP_LIMIT else "Fail")
    m4.metric("Pressure margin", f"{pressure_margin:.3f} MPa", "Remaining" if pressure_margin >= 0 else "Exceeded", delta_color="normal" if pressure_margin >= 0 else "inverse")
    st.subheader("Trial screening")
    st.dataframe(trials[["μinj (cP)", "Endpoint M", "Δp (MPa)", "M ≤ 1", "Δp ≤ 4 MPa", "Overall"]], use_container_width=True, hide_index=True)
    with st.expander("Show pressure substitutions for all six prescribed viscosities"):
        st.write(f"Current pressure coefficient = (0.50/1.00) × (100/{k:.2f}) × ({q:.2f}/100) = {(DP_REF/MU_REF)*(K_REF/k)*(q/Q_REF):.6f} MPa per cP.")
        for test_mu in TRIAL_MUS:
            st.write(f"At μinj = {test_mu:.1f} cP: Δp = 0.50 × ({test_mu:.1f}/1.0) × (100/{k:.2f}) × ({q:.2f}/100) = {pressure_drop(test_mu):.4f} MPa.")
        st.write(f"Pressure upper bound: μinj,max = 4.00 / {(DP_REF/MU_REF)*(K_REF/k)*(q/Q_REF):.6f} = {mu_max:.3f} cP.")
    if continuous_feasible:
        if selected_trial is not None:
            st.success(f"Lowest feasible value in the six-value trial list: {selected_trial:.1f} cP.")
        else:
            extra_mu = 0.5 * (mu_min + mu_max)
            st.warning(f"The continuous interval is nonempty, but none of the six listed trial values fits. An additional midpoint trial of {extra_mu:.3f} cP is proposed.")
            st.write(f"At {extra_mu:.3f} cP: M = {mobility_ratio(extra_mu):.4f}; Δp = {pressure_drop(extra_mu):.3f} MPa.")
    else:
        st.warning("No viscosity can satisfy both constraints at the current k and q. Consider reducing rate or changing the design assumptions; do not report a feasible choice.")

    # Separate graph 1: endpoint mobility ratio
    mu_plot_max = max(15.0, mu_max * 1.25 if np.isfinite(mu_max) else 15.0, mu_min * 1.25)
    mu_x = np.linspace(0.2, min(mu_plot_max, 100.0), 250)
    fig_m = go.Figure()
    fig_m.add_trace(go.Scatter(x=mu_x, y=[mobility_ratio(x) for x in mu_x], mode="lines", name="Endpoint mobility ratio M", line=dict(color="#087E8B", width=3)))
    fig_m.add_hline(y=1.0, line_dash="dash", line_color="#B94141", annotation_text="Mobility limit M = 1")
    fig_m.add_vline(x=mu_inj, line_dash="dot", line_color="#D49A32", annotation_text=f"Selected {mu_inj:g} cP")
    fig_m.update_layout(title="Graph 1 — Injectant viscosity versus endpoint mobility ratio", xaxis_title="Injectant viscosity, μinj (cP)", yaxis_title="Endpoint mobility ratio, M (dimensionless)", height=430, template="plotly_white", margin=dict(t=65,b=45))
    st.plotly_chart(fig_m, use_container_width=True)
    st.caption("The mobility constraint is satisfied below or at M = 1; the minimum required viscosity is the crossing point.")

    # Separate graph 2: segment pressure drop
    fig_p = go.Figure()
    fig_p.add_trace(go.Scatter(x=mu_x, y=[pressure_drop(x) for x in mu_x], mode="lines", name="Segment pressure drop", line=dict(color="#D49A32", width=3)))
    fig_p.add_hline(y=DP_LIMIT, line_dash="dash", line_color="#B94141", annotation_text="Pressure limit = 4.0 MPa")
    fig_p.add_vline(x=mu_inj, line_dash="dot", line_color="#087E8B", annotation_text=f"Selected {mu_inj:g} cP")
    fig_p.update_layout(title="Graph 2 — Injectant viscosity versus segment pressure drop", xaxis_title="Injectant viscosity, μinj (cP)", yaxis_title="Segment pressure drop, Δp (MPa)", height=430, template="plotly_white", margin=dict(t=65,b=45))
    st.plotly_chart(fig_p, use_container_width=True)
    st.caption("The pressure constraint is satisfied at or below Δp = 4.0 MPa. This is the specified injection segment only.")

# ============================================================
# TAB 5 — CAPILLARY TRAPPING
# ============================================================

with tabs[4]:
    st.header("Capillary Trapping and IFT Scaling")
    st.latex(r"P_c=\frac{2\sigma\cos\theta}{r}")
    st.latex(r"\frac{P_{c,new}}{P_{c,initial}}=\frac{\sigma_{new}}{\sigma_{initial}}=f_\sigma")
    c1, c2 = st.columns(2)
    c1.metric("New / initial capillary-pressure scale", f"{f_sigma:.3f}")
    c2.metric("Capillary-pressure scale reduction", f"{(1-f_sigma)*100:.1f}%")
    st.write(f"With the current IFT multiplier, the new capillary-pressure scale is {f_sigma*100:.1f}% of the initial scale.")
    st.markdown('<div class="warn"><b>Model boundary:</b> this calculation does not predict a new Sor, Ev, displacement efficiency or incremental recovery. A lower capillary-pressure scale is not a numerical recovery forecast.</div>', unsafe_allow_html=True)

# ============================================================
# TAB 6 — SENSITIVITY STUDIES AND OWN SCENARIO
# ============================================================

with tabs[5]:
    st.header("Sensitivity Analysis")
    st.write("Each required sensitivity starts independently from the original assigned Case E baseline, rather than stacking changes.")

    # Oil viscosity +50%
    oil50 = 1.5 * 14.0
    oil50_min, oil50_max = viscosity_bounds(oil_viscosity=oil50, permeability=120.0, rate=100.0)
    oil50_trials = trial_table(oil_viscosity=oil50, permeability=120.0, rate=100.0)
    oil50_fit = oil50_trials[oil50_trials["Overall"] == "Feasible"]
    with st.expander("Study 1 — Oil viscosity increased by 50%", expanded=True):
        st.write(f"μo = 21 cP; k = 120 mD; q = 100 reservoir m³/day. New continuous interval: **{oil50_min:.3f}–{oil50_max:.3f} cP**.")
        st.dataframe(oil50_trials, use_container_width=True, hide_index=True)
        if not oil50_fit.empty:
            st.success("Feasible prescribed trial(s): " + ", ".join(f"{x:g} cP" for x in oil50_fit["μinj (cP)"].tolist()))
        elif oil50_min <= oil50_max:
            xadd = 0.5*(oil50_min+oil50_max)
            st.info(f"No prescribed trial fits; test additional value {xadd:.3f} cP: M={mobility_ratio(xadd, oil50):.4f}, Δp={pressure_drop(xadd,120,100):.3f} MPa.")
        else:
            st.error("No feasible interval under this sensitivity.")
        st.caption("Interpretation: increasing μo raises the minimum injectant viscosity needed for M ≤ 1, while the pressure upper bound is unchanged because k and q are unchanged.")

    # Permeability -50%
    lowk = 60.0
    lowk_min, lowk_max = viscosity_bounds(oil_viscosity=14.0, permeability=lowk, rate=100.0)
    qmax = (DP_LIMIT * MU_REF * lowk * Q_REF) / (DP_REF * K_REF * lowk_min)
    qmax_dp = pressure_drop(lowk_min, lowk, qmax)
    qmax_M = mobility_ratio(lowk_min, 14.0)
    with st.expander("Study 2 — Permeability reduced by 50% and rate ceiling", expanded=True):
        st.write(f"k = 60 mD; original μo = 14 cP and q = 100 reservoir m³/day.")
        st.write(f"Mobility lower bound = **{lowk_min:.3f} cP**; pressure upper bound = **{lowk_max:.3f} cP**.")
        st.error("No feasible interval at 100 reservoir m³/day because the mobility lower bound exceeds the pressure upper bound.")
        st.latex(r"q_{max}=\frac{\Delta p_{max}\,\mu_{ref}\,k\,q_{ref}}{\Delta p_{ref}\,k_{ref}\,\mu_{inj,min}}")
        st.metric("Maximum continuous rate qmax", f"{qmax:.2f} reservoir m³/day")
        st.write(f"At qmax = {qmax:.2f} and μinj = {lowk_min:.3f} cP: M = {qmax_M:.4f}; Δp = {qmax_dp:.3f} MPa; pressure margin = {DP_LIMIT-qmax_dp:.3f} MPa.")
        st.caption("The mathematical rate ceiling occurs at both constraints exactly; equality leaves zero pressure margin. A practical operating rate should be below qmax.")

    # IFT
    with st.expander("Study 3 — IFT multiplier fσ = 0.10", expanded=True):
        st.write("At fixed throat radius and contact angle, Pc,new / Pc,initial = 0.10. The capillary-pressure scale is reduced by 90%.")
        st.warning("This does not mean Sor falls by 90%, nor does it establish a 90% or 30-percentage-point recovery increase.")

    # Own scenario q=80
    own_q = 80.0
    own_min, own_max = viscosity_bounds(oil_viscosity=14.0, permeability=120.0, rate=own_q)
    own_M = mobility_ratio(6.0, 14.0)
    own_dp = pressure_drop(6.0, 120.0, own_q)
    own_fw = local_fractional_flow(6.0)
    with st.expander("Study 4 — Own scenario: injection rate reduced to 80 reservoir m³/day", expanded=True):
        st.write("Prediction: reducing rate should lower Δp and increase the pressure-limited maximum viscosity, while M and local fw remain unchanged if fluid viscosities and relative permeabilities are unchanged.")
        st.write(f"New interval: **{own_min:.2f}–{own_max:.2f} cP**. Feasible prescribed trials: 6, 8 and 10 cP. Lowest feasible trial: 6 cP.")
        own_table = pd.DataFrame([
            ["Minimum viscosity", own_min, "cP"], ["Maximum viscosity", own_max, "cP"],
            ["M at 6 cP", own_M, "dimensionless"], ["Δp at 6 cP", own_dp, "MPa"],
            ["Pressure margin at 6 cP", DP_LIMIT-own_dp, "MPa"], ["Local fw at 6 cP", own_fw, "dimensionless"],
        ], columns=["Output", "Own scenario result", "Unit"])
        st.dataframe(own_table, use_container_width=True, hide_index=True)
        st.caption("Independent hand checks: Δp = 0.50 × (6/1) × (100/120) × (80/100) = 2.00 MPa; M = 0.30 × 14 / (0.80 × 6) = 0.875.")

    # Downloadable scenario table for reproducibility
    scenario_export = pd.DataFrame([
        ["Baseline current inputs", mu_o, k, q, mu_min, mu_max, M_selected, dp_selected, pressure_margin],
        ["Oil viscosity +50%", 21.0, 120.0, 100.0, oil50_min, oil50_max, np.nan, np.nan, np.nan],
        ["Permeability -50%", 14.0, 60.0, 100.0, lowk_min, lowk_max, np.nan, np.nan, np.nan],
        ["Low-k rate ceiling", 14.0, 60.0, qmax, lowk_min, lowk_min, qmax_M, qmax_dp, DP_LIMIT-qmax_dp],
        ["Own scenario: rate 80", 14.0, 120.0, 80.0, own_min, own_max, own_M, own_dp, DP_LIMIT-own_dp],
    ], columns=["Scenario", "μo (cP)", "k (mD)", "q (res m³/day)", "μmin (cP)", "μmax (cP)", "M", "Δp (MPa)", "Pressure margin (MPa)"])
    st.download_button("Download scenario results (CSV)", scenario_export.to_csv(index=False).encode("utf-8"), "case_E_sensitivity_results.csv", "text/csv")

# ============================================================
# TAB 7 — VERIFICATION TESTS
# ============================================================

with tabs[6]:
    st.header("Tool Verification — Expected versus Calculated")
    st.write("The following are reproducible test calculations generated by the tool. Review the expected value, computed value and pass/fail result; save this table as evidence after you have personally run the app.")

    # Reference pressure check
    ref_dp = pressure_drop(MU_REF, K_REF, Q_REF)
    # Ev = 1 full contact
    full = oil_inventory(1.0)
    # Double viscosity at baseline conditions from 6 to 12 cP
    M6, M12 = mobility_ratio(6.0, 14.0), mobility_ratio(12.0, 14.0)
    dp6, dp12 = pressure_drop(6.0, 120.0, 100.0), pressure_drop(12.0, 120.0, 100.0)
    invalid_k_message = validate_inputs(14.0, 0.0, 100.0, 0.65, 6.0, 1.0)
    invalid_ev_message = validate_inputs(14.0, 120.0, 100.0, 1.2, 6.0, 1.0)
    tests = [
        ["Reference pressure", "0.50 MPa", f"{ref_dp:.3f} MPa", abs(ref_dp-0.50)<1e-9],
        ["Full contact: produced oil", "45,000 reservoir m³", f"{full['produced']:,.0f} reservoir m³", abs(full['produced']-45000)<1e-8],
        ["Full contact: contacted residual", "25,000 reservoir m³", f"{full['contacted_residual']:,.0f} reservoir m³", abs(full['contacted_residual']-25000)<1e-8],
        ["Full contact: uncontacted oil", "0 reservoir m³", f"{full['uncontacted']:,.0f} reservoir m³", abs(full['uncontacted'])<1e-8],
        ["Full contact: oil balance", "70,000 = 45,000 + 25,000 + 0", f"{full['closure']:,.0f} reservoir m³ total", abs(full['closure_error'])<1e-8],
        ["Double μinj: M response (6 to 12 cP)", "0.875 to 0.4375 (halves)", f"{M6:.4f} to {M12:.4f}", abs(M12-M6/2)<1e-9],
        ["Double μinj: Δp response (6 to 12 cP)", "2.50 to 5.00 MPa (doubles)", f"{dp6:.2f} to {dp12:.2f} MPa", abs(dp12-2*dp6)<1e-9],
        ["Invalid permeability k = 0", "Reject; no valid pressure result", invalid_k_message or "Not rejected", invalid_k_message is not None],
        ["Invalid contacted fraction Ev = 1.2", "Reject; Ev must be 0–1", invalid_ev_message or "Not rejected", invalid_ev_message is not None],
    ]
    verification_df = pd.DataFrame(tests, columns=["Verification test", "Expected / manual reference", "Calculated / tool check", "Pass"])
    st.dataframe(verification_df, use_container_width=True, hide_index=True)
    if all(x[3] for x in tests):
        st.success("All programmed verification checks pass against their expected values.")
    else:
        st.error("At least one verification check failed. Review the calculation functions.")
    st.markdown("**How invalid inputs are handled:** the live sidebar prevents k ≤ 0 and Ev outside 0–1 from being submitted. The verification table records the expected rejection behaviour; it does not send invalid values into the calculation engine.")
    st.download_button("Download verification record (CSV)", verification_df.to_csv(index=False).encode("utf-8"), "case_E_verification.csv", "text/csv")

# ============================================================
# TAB 8 — LEARNING RECORD
# ============================================================

with tabs[7]:
    st.header("Learning Record and Manual-versus-Tool Comparisons")
    st.subheader("Initial predictions to retain and evaluate")
    st.markdown("1. **Higher injectant viscosity:** predicted to lower endpoint M but increase segment Δp.\n2. **Lower permeability:** predicted to increase pressure demand and narrow or eliminate the feasible interval.\n3. **Greater contacted fraction:** predicted to reduce oil in uncontacted pores while increasing the volume of contacted residual oil; it does not eliminate residual oil in contacted pores.")
    st.subheader("Six required manual-versus-tool comparisons")
    baseline_manual = {
        "Produced oil": 29250.0,
        "Baseline M at water viscosity": 5.25,
        "Selected pressure drop (6 cP baseline)": 2.50,
        "Selected local fw (6 cP baseline)": 0.4375,
        "Low-k rate ceiling": 91.4285714286,
        "Capillary ratio at fσ = 0.10": 0.10,
    }
    baseline_tool = {
        "Produced oil": oil_inventory(0.65)["produced"],
        "Baseline M at water viscosity": mobility_ratio(1.0, 14.0),
        "Selected pressure drop (6 cP baseline)": pressure_drop(6.0, 120.0, 100.0),
        "Selected local fw (6 cP baseline)": local_fractional_flow(6.0),
        "Low-k rate ceiling": qmax,
        "Capillary ratio at fσ = 0.10": 0.10,
    }
    comparison_units = {
        "Produced oil": "reservoir m³",
        "Baseline M at water viscosity": "dimensionless",
        "Selected pressure drop (6 cP baseline)": "MPa",
        "Selected local fw (6 cP baseline)": "dimensionless",
        "Low-k rate ceiling": "reservoir m³/day",
        "Capillary ratio at fσ = 0.10": "dimensionless",
    }
    comparison_locations = {
        "Produced oil": "Manual PDF pp. 1–2 / Oil Inventory tab",
        "Baseline M at water viscosity": "Manual PDF pp. 2–3 / Mobility tab",
        "Selected pressure drop (6 cP baseline)": "Manual PDF pp. 5–6 / Pressure tab",
        "Selected local fw (6 cP baseline)": "Manual PDF pp. 3–4 / Mobility tab",
        "Low-k rate ceiling": "Manual PDF pp. 8–9 / Sensitivity tab",
        "Capillary ratio at fσ = 0.10": "Manual PDF pp. 7–8 / Capillary tab",
    }
    comparison_rows = []
    for label, manual_value in baseline_manual.items():
        tool_value = baseline_tool[label]
        comparison_rows.append([label, manual_value, tool_value, abs(manual_value-tool_value), comparison_units[label], comparison_locations[label]])
    comparisons = pd.DataFrame(comparison_rows, columns=["Quantity", "Manual reference", "Tool value (baseline inputs)", "Absolute difference", "Unit", "Location"])
    st.dataframe(comparisons, use_container_width=True, hide_index=True)
    st.caption("These six comparisons are evaluated at the original Case E baseline, independently of any live sidebar changes. The capillary comparison is specifically the required fσ = 0.10 sensitivity.")

    st.subheader("Two evidence-based reflections")
    st.markdown("**Reflection 1 — viscosity trade-off confirmed:** increasing μinj reduces M in inverse proportion but increases Δp in direct proportion at fixed k and q. The 6-to-12 cP check changes M from 0.875 to 0.4375 and Δp from 2.50 to 5.00 MPa. Therefore, the best choice must satisfy both constraints, not optimize M alone.")
    st.markdown("**Reflection 2 — permeability sensitivity confirmed:** reducing k from 120 to 60 mD lowers the pressure upper bound to 4.80 cP while the mobility lower bound remains 5.25 cP. There is no feasible interval at 100 m³/day. The calculated rate ceiling is 91.43 m³/day, where Δp = 4.00 MPa and pressure margin is zero. The own scenario at 80 m³/day has a 2.00 MPa pressure drop at 6 cP, independently checked by hand.")
    st.subheader("Implementation explanation")
    st.write("The editable inputs are in the left sidebar. The main calculation functions are `oil_inventory()`, `mobility_ratio()`, `local_fractional_flow()`, `pressure_drop()` and `viscosity_bounds()` in the source file `streamlit_app.py`. The mobility and pressure functions implement the equations displayed in their respective tabs. Their outputs are checked against manual substitutions and the verification cases. The sensitivity functions call the same equations with scenario-specific inputs rather than altering the baseline values.")
    st.subheader("AI / software assistance disclosure — edit to match what you actually did")
    st.write("AI assistance was used to help structure and debug the Streamlit interface and calculation code. The student must independently run the tool, compare outputs with the handwritten calculations, inspect the inputs and equations, and be able to explain the implementation. Replace or supplement this note with an accurate account of the assistance and checks personally completed.")

# ============================================================
# TAB 9 — MANUAL CALCULATIONS PDF
# ============================================================

with tabs[8]:
    st.header("Handwritten Manual Calculations")
    st.write("The scanned handwritten workings are provided as the manual calculation evidence for the Case E inventory, mobility, fractional-flow, pressure, capillary and sensitivity calculations.")
    candidates = [
        Path(__file__).parent / "Mannual Calculation.pdf",
        Path(__file__).parent / "Manual Calculation.pdf",
        Path(__file__).parent / "manual_calculations.pdf",
    ]
    pdf_path = next((p for p in candidates if p.exists()), None)
    if pdf_path:
        pdf_bytes = pdf_path.read_bytes()
        st.success(f"Manual calculation PDF loaded: {pdf_path.name}")
        st.download_button("⬇️ Download handwritten calculations (PDF)", pdf_bytes, file_name="Case_E_Manual_Calculations.pdf", mime="application/pdf", use_container_width=True)
        encoded = base64.b64encode(pdf_bytes).decode("ascii")
        st.markdown(f"""
        <div style="border:1px solid #D5E1E7;border-radius:12px;overflow:hidden;">
          <iframe src="data:application/pdf;base64,{encoded}" width="100%" height="900" style="border:0;" title="Case E handwritten calculations"></iframe>
        </div>
        """, unsafe_allow_html=True)
        st.caption("The original scanned handwriting is displayed without rewriting or altering the submitted pages.")
    else:
        st.error("PDF not found. Upload the scanned PDF to the same GitHub repository folder as streamlit_app.py. Accepted filenames: Mannual Calculation.pdf, Manual Calculation.pdf or manual_calculations.pdf.")
        st.code("Repository root/\n├── streamlit_app.py\n└── Mannual Calculation.pdf")

# ============================================================
# TAB 10 — ONE-PAGE ENGINEERING SUMMARY
# ============================================================

with tabs[9]:
    st.header("Engineering Summary — Case E")
    st.caption("Concise summary of the baseline model and required sensitivities. Values update with current sidebar inputs where applicable.")
    if continuous_feasible and selected_trial is not None:
        rec_text = f"The lowest feasible value in the six prescribed trial viscosities is {selected_trial:.1f} cP. At this value, M = {mobility_ratio(selected_trial):.3f}, Δp = {pressure_drop(selected_trial):.3f} MPa and pressure margin = {DP_LIMIT-pressure_drop(selected_trial):.3f} MPa."
    elif continuous_feasible:
        mid = 0.5*(mu_min+mu_max)
        rec_text = f"The continuous feasible interval is nonempty ({mu_min:.2f}–{mu_max:.2f} cP), but no prescribed trial value lies inside it. An additional value such as {mid:.2f} cP should be verified before recommendation."
    else:
        rec_text = f"No feasible injectant viscosity exists at the current inputs because the mobility lower bound ({mu_min:.2f} cP) exceeds the pressure upper bound ({mu_max:.2f} cP)."
    st.markdown(f"""
    **Assigned case:** E (ID last digit 4 or 9). Baseline values: μo = 14 cP, k = 120 mD, Ev = 0.65, q = 100 reservoir m³/day. Initial oil is 70,000 reservoir m³. At the baseline snapshot, produced oil is 29,250 reservoir m³, residual oil in contacted pores is 16,250 reservoir m³, and oil in uncontacted pores is 24,500 reservoir m³. Total remaining oil is 40,750 reservoir m³. Produced stock-tank oil is 24,375 ST m³, displacement efficiency is 64.29%, and overall recovery is 41.79%.

    **Baseline viscosity decision:** the continuous feasible interval is 5.25–9.60 cP. {rec_text}

    **Sensitivity findings:** increasing oil viscosity by 50% raises the mobility lower bound to 7.875 cP while the pressure upper bound remains 9.60 cP; 8 cP is the only feasible prescribed trial. Reducing permeability by 50% gives a 5.25 cP mobility lower bound and a 4.80 cP pressure upper bound, so no feasible interval exists at 100 m³/day. The low-permeability rate ceiling is 91.43 reservoir m³/day, where M = 1 and Δp = 4.00 MPa, leaving no pressure margin. An own scenario with q = 80 m³/day expands the upper viscosity bound to 12.00 cP; at 6 cP, Δp = 2.00 MPa and M = 0.875. An IFT multiplier of 0.10 reduces the capillary-pressure scale to 10% of its initial value, without predicting Sor or recovery.

    **Recommendation and limitations:** viscosity selection must balance mobility control and pressure demand. Better mobility control may help contact bypassed oil, but endpoint M does not calculate a new Ev. The pressure relation is a calibrated ideal-Newtonian scaling for the specified injection segment only; it is not a full wellbore/reservoir/fracture-pressure model. The capillary module changes the Pc scale only and does not forecast Sor or incremental recovery. Before field application, obtain representative reservoir-condition fluid viscosities, relative-permeability data, spatial permeability and injection geometry, pressure measurements and coreflood/IFT evidence.
    """)
    st.info("This is a model-generated draft summary. Before submission, confirm it against the final saved baseline run and your own verified observations; do not submit statements as observed unless you have personally checked them.")

# ============================================================
# TAB 11 — RUN GUIDE / README
# ============================================================

with tabs[10]:
    st.header("How to Open, Run and Reproduce the Tool")
    st.markdown("""
    **Hosted access:** open the Streamlit Community Cloud link supplied with the submission.

    **Editable implementation:** the GitHub repository contains `streamlit_app.py`, `pyproject.toml` and `requirements.txt`. The Python source exposes the equations and calculation functions.

    **Local run (free software):**
    1. Install Python 3.10 or later.
    2. Download or clone the complete repository into one folder.
    3. Open a terminal in that folder.
    4. Install dependencies with `pip install -r requirements.txt`.
    5. Run `streamlit run streamlit_app.py`.
    6. Open the local address printed in the terminal.

    **How to use:** change μo, k, q, Ev, selected μinj and fσ in the sidebar. The modules and plots update automatically. Use the Verification tab for programmed reference, full-contact, doubled-viscosity and invalid-input checks. Use the Sensitivity tab for the prescribed studies and downloadable CSV. Use Manual Calculations to view the scanned handwritten PDF.

    **Files required in the repository root:** `streamlit_app.py`, `requirements.txt`, `pyproject.toml` and the manual PDF (`Mannual Calculation.pdf`, `Manual Calculation.pdf` or `manual_calculations.pdf`).

    **Model scope:** this is a transparent screening and learning tool, not a full reservoir simulator. Pressure is for the specified injection segment; capillary scaling does not predict residual saturation or incremental recovery.
    """)

# ---------- Footer ----------
st.divider()
st.caption("PNGE5212 · EOR Bonus Project · Case E | Editable calculations · explicit assumptions · verification evidence")
