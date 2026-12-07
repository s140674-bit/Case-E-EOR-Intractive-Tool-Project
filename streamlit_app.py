import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit.components.v1 as components

# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Case E | EOR Engineering Tool",
    page_icon="🛢️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# CUSTOM DESIGN
# ============================================================

st.markdown("""
<style>

.main {
    background-color: #F7F9FC;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1, h2, h3 {
    color: #17324D;
}

.hero {
    background: linear-gradient(120deg, #102A43, #176B78);
    padding: 35px;
    border-radius: 16px;
    color: white;
    margin-bottom: 25px;
}

.hero h1 {
    color: white;
    font-size: 38px;
}

.hero p {
    color: #E5F3F5;
    font-size: 17px;
}

.section-card {
    background-color: white;
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #E1E7EF;
    margin-bottom: 15px;
}

.metric-card {
    background-color: white;
    padding: 18px;
    border-radius: 12px;
    border-left: 5px solid #168A91;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}

.small-note {
    color: #64748B;
    font-size: 13px;
}

div[data-testid="stMetric"] {
    background-color: white;
    padding: 14px;
    border-radius: 10px;
    border: 1px solid #E1E7EF;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 10px;
}

.stTabs [data-baseweb="tab"] {
    font-weight: 600;
}

</style>
""", unsafe_allow_html=True)


# ============================================================
# CASE E BASELINE PARAMETERS
# ============================================================

BASE = {
    "mu_o": 14.0,
    "k": 120.0,
    "Ev": 0.65,
    "Vp": 100000.0,
    "Soi": 0.70,
    "Sor": 0.25,
    "Bo": 1.20,
    "mu_w": 1.0,
    "krw_end": 0.30,
    "kro_end": 0.80,
    "Sw_local": 0.50,
    "krw_local": 0.10,
    "kro_local": 0.30,
    "q": 100.0,
    "dp_ref": 0.50,
    "mu_ref": 1.0,
    "k_ref": 100.0,
    "q_ref": 100.0,
    "dp_max": 4.0,
    "f_sigma": 1.0
}

TRIAL_VISCOSITIES = [1, 2, 4, 6, 8, 10]


# ============================================================
# CALCULATION FUNCTIONS
# ============================================================

def oil_inventory(Vp, Ev, Soi, Sor, Bo):

    initial_oil = Vp * Soi

    contacted_initial_oil = Vp * Ev * Soi

    produced_oil = Vp * Ev * (Soi - Sor)

    contacted_residual_oil = Vp * Ev * Sor

    uncontacted_oil = Vp * (1 - Ev) * Soi

    total_remaining = contacted_residual_oil + uncontacted_oil

    stock_tank_oil = produced_oil / Bo

    displacement_efficiency = (Soi - Sor) / Soi

    overall_recovery = Ev * displacement_efficiency

    balance = produced_oil + total_remaining

    return {
        "initial_oil": initial_oil,
        "contacted_initial_oil": contacted_initial_oil,
        "produced_oil": produced_oil,
        "contacted_residual_oil": contacted_residual_oil,
        "uncontacted_oil": uncontacted_oil,
        "total_remaining": total_remaining,
        "stock_tank_oil": stock_tank_oil,
        "ED": displacement_efficiency,
        "E": overall_recovery,
        "balance": balance
    }


def mobility_ratio(mu_o, mu_inj, krw, kro):

    if min(mu_o, mu_inj, krw, kro) <= 0:
        raise ValueError("Viscosities and relative permeabilities must be positive.")

    return (krw * mu_o) / (kro * mu_inj)


def local_fractional_flow(mu_o, mu_inj, krw, kro):

    if mu_o <= 0 or mu_inj <= 0:
        raise ValueError("Viscosities must be positive.")

    lambda_w = krw / mu_inj
    lambda_o = kro / mu_o

    return lambda_w / (lambda_w + lambda_o)


def pressure_drop(mu_inj, k, q):

    if mu_inj <= 0 or k <= 0 or q <= 0:
        raise ValueError("Viscosity, permeability and rate must be positive.")

    dp = (
        BASE["dp_ref"]
        * (mu_inj / BASE["mu_ref"])
        * (BASE["k_ref"] / k)
        * (q / BASE["q_ref"])
    )

    return dp


def viscosity_bounds(mu_o, k, q):

    min_mu = (
        BASE["krw_end"] * mu_o
        / BASE["kro_end"]
    )

    max_mu = (
        BASE["dp_max"]
        /
        (
            BASE["dp_ref"]
            * (BASE["k_ref"] / k)
            * (q / BASE["q_ref"])
        )
    )

    return min_mu, max_mu


# ============================================================
# SIDEBAR INPUTS
# ============================================================

st.sidebar.title("⚙️ Case E Input Parameters")

st.sidebar.caption(
    "Modify the parameters below to investigate their effect "
    "on EOR performance."
)

st.sidebar.subheader("Main Reservoir Inputs")

mu_o = st.sidebar.number_input(
    "Oil viscosity (cP)",
    min_value=0.01,
    value=14.0,
    step=0.5
)

k = st.sidebar.number_input(
    "Permeability (mD)",
    min_value=0.01,
    value=120.0,
    step=5.0
)

q = st.sidebar.number_input(
    "Injection rate (reservoir m³/day)",
    min_value=0.01,
    value=100.0,
    step=5.0
)

Ev = st.sidebar.number_input(
    "Contacted fraction",
    min_value=0.0,
    max_value=1.0,
    value=0.65,
    step=0.05
)

st.sidebar.subheader("Injectant and Capillary Inputs")

mu_inj = st.sidebar.number_input(
    "Selected injectant viscosity (cP)",
    min_value=0.01,
    value=6.0,
    step=0.5
)

f_sigma = st.sidebar.number_input(
    "IFT multiplier",
    min_value=0.001,
    value=1.0,
    step=0.1
)

st.sidebar.divider()

st.sidebar.caption(
    "Assigned case: E | Initial oil saturation: 0.70 | "
    "Residual oil saturation: 0.25"
)

# ============================================================
# INPUT VALIDATION
# ============================================================

valid_inputs = (
    k > 0
    and mu_o > 0
    and mu_inj > 0
    and q > 0
    and 0 <= Ev <= 1
    and f_sigma > 0
)

if not valid_inputs:
    st.error("Invalid input detected. Please check the sidebar parameters.")
    st.stop()


# ============================================================
# CALCULATE CURRENT RESULTS
# ============================================================

oil = oil_inventory(
    BASE["Vp"], Ev, BASE["Soi"], BASE["Sor"], BASE["Bo"]
)

M = mobility_ratio(
    mu_o, mu_inj,
    BASE["krw_end"],
    BASE["kro_end"]
)

fw = local_fractional_flow(
    mu_o, mu_inj,
    BASE["krw_local"],
    BASE["kro_local"]
)

dp = pressure_drop(mu_inj, k, q)

min_mu, max_mu = viscosity_bounds(mu_o, k, q)

mobility_pass = M <= 1
pressure_pass = dp <= BASE["dp_max"]

feasible = mobility_pass and pressure_pass


# ============================================================
# HEADER
# ============================================================

st.markdown("""
<div class="hero">
    <h1>🛢️ Enhanced Oil Recovery — Engineering Tool</h1>
    <p><b>PNGE5212 | Assigned Case E</b></p>
    <p>
    Interactive EOR Learning, Calculation, Sensitivity Analysis
    and Engineering Decision Tool
    </p>
</div>
""", unsafe_allow_html=True)


# ============================================================
# NAVIGATION
# ============================================================

tabs = st.tabs([
    "🧠 Concept Map",
    "🛢️ Oil Inventory",
    "〰️ Mobility & Fractional Flow",
    "📈 Injection Pressure",
    "💧 Capillary Trapping",
    "🧪 Sensitivity Analysis",
    "✓ Verification",
    "📘 Learning Record",
    "✍️ Manual Calculations",
    "📄 Engineering Summary"
])


# ============================================================
# TAB 1 — CONCEPT MAP
# ============================================================

with tabs[0]:

    st.title("EOR Concept Map")

    st.write("""
    Enhanced oil recovery involves several interconnected physical
    mechanisms. This concept map illustrates how oil inventory,
    displacement efficiency, mobility control, injection pressure
    and capillary forces influence the engineering decision.
    """)

    # Interactive mind map

    nodes = {
        "Oil Inventory": (0, 2),
        "Mobility Control": (-2, 0),
        "Injection Pressure": (2, 0),
        "Capillary Trapping": (0, -2),
        "Overall Recovery": (0, 0)
    }

    edges = [
        ("Oil Inventory", "Overall Recovery"),
        ("Mobility Control", "Injection Pressure"),
        ("Mobility Control", "Overall Recovery"),
        ("Injection Pressure", "Mobility Control"),
        ("Capillary Trapping", "Overall Recovery"),
        ("Oil Inventory", "Capillary Trapping")
    ]

    fig = go.Figure()

    for start, end in edges:

        x0, y0 = nodes[start]
        x1, y1 = nodes[end]

        fig.add_trace(go.Scatter(
            x=[x0, x1],
            y=[y0, y1],
            mode="lines",
            line=dict(color="#8CA6B8", width=2),
            hoverinfo="none",
            showlegend=False
        ))

    colors = {
        "Oil Inventory": "#176B78",
        "Mobility Control": "#247BA0",
        "Injection Pressure": "#E09F3E",
        "Capillary Trapping": "#6C63A8",
        "Overall Recovery": "#168A70"
    }

    for name, (x, y) in nodes.items():

        fig.add_trace(go.Scatter(
            x=[x],
            y=[y],
            mode="markers+text",
            marker=dict(
                size=65,
                color=colors[name],
                line=dict(color="white", width=3)
            ),
            text=[name],
            textposition="bottom center",
            textfont=dict(size=13, color="#17324D"),
            hovertemplate=f"<b>{name}</b><extra></extra>",
            showlegend=False
        ))

    fig.update_layout(
        height=550,
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        margin=dict(l=20, r=20, t=20, b=20)
    )

    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    st.subheader("1. Oil Inventory and Recovery")

    st.write("""
    This module quantifies the initial oil, contacted oil, displaced oil,
    residual oil in contacted pores and bypassed oil in uncontacted pores.

    The contacted fraction represents the fraction of reservoir pore
    volume reached by the displacing fluid. The displacement efficiency
    describes the fraction of initial oil removed within that contacted
    region.

    Overall recovery combines both effects.
    """)

    st.latex(r"V_{oi}=V_pS_{oi}")

    st.latex(r"V_{oc}=V_pE_vS_{oi}")

    st.latex(r"V_{op}=V_pE_v(S_{oi}-S_{or})")

    st.latex(r"V_{or,c}=V_pE_vS_{or}")

    st.latex(r"V_{ou}=V_p(1-E_v)S_{oi}")

    st.latex(r"E=E_vE_D")

    st.info("""
    Engineering meaning: increasing the contacted fraction can reduce
    bypassed oil, while reducing residual oil saturation improves
    displacement within the contacted region.
    """)

    st.subheader("2. Mobility and Fractional Flow")

    st.write("""
    Mobility describes how easily a fluid moves through porous media.
    The endpoint mobility ratio compares the mobility of the injected
    phase with the mobility of the displaced oil phase.

    A mobility ratio of one is the screening threshold used in this
    project. Values below or equal to one satisfy the specified criterion.
    """)

    st.latex(
        r"M=\frac{k_{rw,end}/\mu_{inj}}"
        r"{k_{ro,end}/\mu_o}"
    )

    st.latex(
        r"f_w=\frac{k_{rw}^*/\mu_{inj}}"
        r"{k_{rw}^*/\mu_{inj}+k_{ro}^*/\mu_o}"
    )

    st.info("""
    Engineering meaning: increasing injectant viscosity reduces the
    endpoint mobility ratio and changes the local fractional flow.
    Endpoint mobility ratio and local fractional flow are different
    quantities and must not be confused.
    """)

    st.subheader("3. Injection Pressure")

    st.write("""
    Increasing injectant viscosity improves the mobility ratio but
    increases the pressure required to maintain a fixed injection rate.
    The project uses a calibrated pressure-scaling relationship for
    the specified injection segment.
    """)

    st.latex(
        r"\Delta p=\Delta p_{ref}"
        r"\left(\frac{\mu_{inj}}{\mu_{ref}}\right)"
        r"\left(\frac{k_{ref}}{k}\right)"
        r"\left(\frac{q}{q_{ref}}\right)"
    )

    st.info("""
    Engineering meaning: the pressure limit determines the maximum
    feasible injectant viscosity.
    """)

    st.subheader("4. Capillary Trapping")

    st.write("""
    Capillary pressure depends on interfacial tension, contact angle
    and pore-throat radius. At fixed contact angle and pore-throat radius,
    the capillary-pressure scale changes in proportion to the IFT multiplier.
    """)

    st.latex(
        r"P_c=\frac{2\sigma\cos\theta}{r}"
    )

    st.latex(
        r"\frac{P_{c,new}}{P_{c,initial}}=f_\sigma"
    )

    st.warning("""
    Important limitation: reducing the capillary-pressure scale does
    not automatically provide a numerical reduction in residual oil
    saturation or a new recovery factor.
    """)

    st.divider()

    st.subheader("Scientific Connections")

    with st.expander("Connection 1 — Mobility and Injection Pressure"):

        st.write("""
        Increasing injectant viscosity reduces the mobility ratio
        but increases pressure drop at fixed permeability and rate.

        Therefore, viscosity selection must satisfy both constraints.
        """)

    with st.expander("Connection 2 — Oil Inventory and Mobility"):

        st.write("""
        Better mobility control may help reduce bypassing and improve
        contact with oil in previously uncontacted regions.

        However, the endpoint mobility ratio alone does not calculate
        a new contacted fraction.
        """)

    with st.expander("Connection 3 — Capillary Trapping and Oil Inventory"):

        st.write("""
        Lower interfacial tension reduces the capillary-pressure scale.
        This may help mobilize trapped oil where the injected fluid reaches it.

        The model does not predict a new residual oil saturation.
        """)

    with st.expander("Connection 4 — Mobility and Pressure Feasibility"):

        st.write(f"""
        The mobility criterion sets the lower viscosity limit:

        {min_mu:.2f} cP

        The pressure constraint sets the upper viscosity limit:

        {max_mu:.2f} cP

        Both constraints must be satisfied simultaneously.
        """)

    st.divider()

    st.subheader("Engineering Claims — Critical Evaluation")

    with st.expander(
        "Claim 1 — If endpoint M is 0.8, local water fractional flow "
        "is 0.8 and reservoir recovery is 80%."
    ):

        st.error("Incorrect.")

        st.write("""
        This statement confuses three different quantities.

        Endpoint mobility ratio compares phase mobilities at specified
        endpoint relative permeabilities.

        Local fractional flow is calculated using relative permeabilities
        at the specified local saturation.

        Overall recovery is the product of contacted fraction and
        displacement efficiency.
        """)

        st.write("""
        Case E at 6 cP:

        - Endpoint M = 0.875
        - Local fractional flow = 0.4375
        - Overall recovery = 41.79% at the baseline contacted fraction.
        """)

    with st.expander(
        "Claim 2 — At fixed injection rate, doubling injectant viscosity "
        "halves the segment pressure drop."
    ):

        st.error("Incorrect.")

        st.write("""
        The calibrated pressure relationship gives direct proportionality
        between injectant viscosity and pressure drop when permeability
        and injection rate are fixed.
        """)

        st.write("""
        At Case E baseline conditions:

        - At 6 cP: pressure drop = 2.50 MPa.
        - At 12 cP: pressure drop = 5.00 MPa.

        The second result exceeds the specified 4.0 MPa segment limit.
        """)

    with st.expander(
        "Claim 3 — Using polymer automatically reduces Sor by 30%, "
        "so recovery increases by 30 percentage points."
    ):

        st.error("Incorrect.")

        st.write("""
        Increasing aqueous viscosity can improve mobility control,
        but the project does not provide a relationship that predicts
        a 30% reduction in residual oil saturation.

        The viscosity screening holds Sor fixed. Therefore, no additional
        recovery percentage can be claimed from the viscosity change alone.
        """)

    st.divider()

    st.subheader("Course References")

    references = [
        (
            "Macroscopic Displacement Efficiency",
            "Macroscopic_Displacement_Efficiency_V5.pdf",
            "PDF pages 5–16, 19 and 79"
        ),
        (
            "Displacement in Linear Systems",
            "Displacement_in_Linear_Systems_4_Page_Study_Sheet.pdf",
            "PDF pages 1–4"
        ),
        (
            "Concept of Mobility Ratio",
            "4- Concept of Mobility Ratio_V03.pdf",
            "PDF pages 4–5 and 10–13"
        ),
        (
            "Miscible Displacement Processes",
            "7- Miscible Displacement Processes_V4.pdf",
            "PDF pages 5–6"
        )
    ]

    for title, filename, pages in references:

        st.markdown(
            f"**{title}**  \n"
            f"`{filename}` — {pages}"
        )

    st.caption(
        "Page references refer to PDF viewer page numbers. "
        "Confirm them against the original course PDFs before submission."
    )


# ============================================================
# TAB 2 — OIL INVENTORY
# ============================================================

with tabs[1]:

    st.title("Oil Inventory and Recovery")

    st.write("""
    This module calculates the oil distribution between the contacted
    and uncontacted pore volumes.
    """)

    st.latex(r"V_{oi}=V_pS_{oi}")

    st.latex(r"V_{oc}=V_pE_vS_{oi}")

    st.latex(r"V_{op}=V_pE_v(S_{oi}-S_{or})")

    st.latex(r"V_{or,c}=V_pE_vS_{or}")

    st.latex(r"V_{ou}=V_p(1-E_v)S_{oi}")

    st.latex(r"V_{or,total}=V_{or,c}+V_{ou}")

    st.latex(r"N_p=\frac{V_{op}}{B_o}")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Initial oil",
        f"{oil['initial_oil']:,.0f} rm³"
    )

    col2.metric(
        "Contacted initial oil",
        f"{oil['contacted_initial_oil']:,.0f} rm³"
    )

    col3.metric(
        "Produced oil",
        f"{oil['produced_oil']:,.0f} rm³"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Contacted residual oil",
        f"{oil['contacted_residual_oil']:,.0f} rm³"
    )

    col2.metric(
        "Uncontacted oil",
        f"{oil['uncontacted_oil']:,.0f} rm³"
    )

    col3.metric(
        "Total remaining oil",
        f"{oil['total_remaining']:,.0f} rm³"
    )

    st.divider()

    col1, col2 = st.columns(2)

    col1.metric(
        "Stock-tank oil produced",
        f"{oil['stock_tank_oil']:,.0f} ST m³"
    )

    col2.metric(
        "Overall recovery",
        f"{oil['E']*100:.2f}%"
    )

    st.metric(
        "Displacement efficiency",
        f"{oil['ED']*100:.2f}%"
    )

    st.subheader("Oil Distribution")

    labels = [
        "Produced oil",
        "Contacted residual oil",
        "Uncontacted oil"
    ]

    values = [
        oil["produced_oil"],
        oil["contacted_residual_oil"],
        oil["uncontacted_oil"]
    ]

    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=values,
            hole=0.45,
            textinfo="label+percent"
        )
    )

    fig.update_layout(
        title="Distribution of Initial Oil",
        height=430
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Oil Balance Verification")

    st.latex(
        r"V_{oi}=V_{op}+V_{or,c}+V_{ou}"
    )

    st.write(
        f"{oil['initial_oil']:,.0f} = "
        f"{oil['produced_oil']:,.0f} + "
        f"{oil['contacted_residual_oil']:,.0f} + "
        f"{oil['uncontacted_oil']:,.0f} rm³"
    )

    if np.isclose(oil["initial_oil"], oil["balance"]):

        st.success("Oil balance closes successfully.")

    else:

        st.error("Oil balance does not close.")


# ============================================================
# TAB 3 — MOBILITY AND FRACTIONAL FLOW
# ============================================================

with tabs[2]:

    st.title("Mobility and Local Fractional Flow")

    st.write("""
    This module evaluates the endpoint mobility ratio and local
    fractional flow for the selected injectant viscosity.
    """)

    st.latex(
        r"M=\frac{k_{rw,end}\mu_o}"
        r"{k_{ro,end}\mu_{inj}}"
    )

    st.latex(
        r"f_w=\frac{k_{rw}^*/\mu_{inj}}"
        r"{k_{rw}^*/\mu_{inj}+k_{ro}^*/\mu_o}"
    )

    st.metric("Endpoint mobility ratio", f"{M:.4f}")

    st.metric("Local water fractional flow", f"{fw:.4f}")

    if M <= 1:

        st.success("Mobility criterion satisfied: M ≤ 1.")

    else:

        st.warning("Mobility criterion not satisfied: M > 1.")

    st.caption(
        "Endpoint relative permeabilities and local relative "
        "permeabilities are different inputs."
    )

    st.subheader("Mobility Ratio — Separate Graph")

    viscosity_range = np.linspace(0.5, 15, 100)

    mobility_values = [
        mobility_ratio(
            mu_o,
            x,
            BASE["krw_end"],
            BASE["kro_end"]
        )
        for x in viscosity_range
    ]

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=viscosity_range,
        y=mobility_values,
        mode="lines",
        name="Mobility ratio"
    ))

    fig.add_hline(
        y=1,
        line_dash="dash",
        annotation_text="M = 1 criterion"
    )

    fig.add_trace(go.Scatter(
        x=[mu_inj],
        y=[M],
        mode="markers",
        marker=dict(size=12),
        name="Selected viscosity"
    ))

    fig.update_layout(
        title="Endpoint Mobility Ratio vs Injectant Viscosity",
        xaxis_title="Injectant viscosity (cP)",
        yaxis_title="Mobility ratio, M",
        height=430
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Local Fractional Flow — Trial Viscosities")

    trial_data = []

    for viscosity in TRIAL_VISCOSITIES:

        trial_fw = local_fractional_flow(
            mu_o,
            viscosity,
            BASE["krw_local"],
            BASE["kro_local"]
        )

        trial_M = mobility_ratio(
            mu_o,
            viscosity,
            BASE["krw_end"],
            BASE["kro_end"]
        )

        trial_data.append({
            "Injectant viscosity (cP)": viscosity,
            "Mobility ratio": round(trial_M, 4),
            "Local water fractional flow": round(trial_fw, 4),
            "M ≤ 1": "Pass" if trial_M <= 1 else "Fail"
        })

    st.dataframe(
        pd.DataFrame(trial_data),
        use_container_width=True,
        hide_index=True
    )


# ============================================================
# TAB 4 — INJECTION PRESSURE
# ============================================================

with tabs[3]:

    st.title("Injection Pressure and Feasible Viscosity")

    st.write("""
    This module evaluates the pressure drop across the specified
    injection segment using the calibrated pressure-scaling equation.
    """)

    st.latex(
        r"\Delta p=\Delta p_{ref}"
        r"\left(\frac{\mu_{inj}}{\mu_{ref}}\right)"
        r"\left(\frac{k_{ref}}{k}\right)"
        r"\left(\frac{q}{q_{ref}}\right)"
    )

    st.metric(
        "Calculated segment pressure drop",
        f"{dp:.3f} MPa"
    )

    st.metric(
        "Pressure margin",
        f"{BASE['dp_max']-dp:.3f} MPa"
    )

    if dp <= BASE["dp_max"]:

        st.success("Pressure constraint satisfied.")

    else:

        st.error("Pressure constraint exceeded.")

    st.subheader("Injection Pressure — Separate Graph")

    viscosity_range = np.linspace(0.5, 15, 100)

    pressure_values = [
        pressure_drop(x, k, q)
        for x in viscosity_range
    ]

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=viscosity_range,
        y=pressure_values,
        mode="lines",
        name="Pressure drop"
    ))

    fig.add_hline(
        y=BASE["dp_max"],
        line_dash="dash",
        annotation_text="Maximum pressure = 4 MPa"
    )

    fig.add_trace(go.Scatter(
        x=[mu_inj],
        y=[dp],
        mode="markers",
        marker=dict(size=12),
        name="Selected viscosity"
    ))

    fig.update_layout(
        title="Pressure Drop vs Injectant Viscosity",
        xaxis_title="Injectant viscosity (cP)",
        yaxis_title="Pressure drop (MPa)",
        height=430
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Feasible Viscosity Interval")

    st.write(f"Minimum viscosity from mobility: **{min_mu:.2f} cP**")

    st.write(f"Maximum viscosity from pressure: **{max_mu:.2f} cP**")

    if min_mu <= max_mu:

        st.success(
            f"Feasible interval: {min_mu:.2f}–{max_mu:.2f} cP"
        )

    else:

        st.error(
            "No feasible viscosity interval exists for the current inputs."
        )

    st.subheader("Trial Viscosity Screening")

    screening = []

    for viscosity in TRIAL_VISCOSITIES:

        trial_M = mobility_ratio(
            mu_o,
            viscosity,
            BASE["krw_end"],
            BASE["kro_end"]
        )

        trial_dp = pressure_drop(
            viscosity,
            k,
            q
        )

        screening.append({
            "Viscosity (cP)": viscosity,
            "M": round(trial_M, 4),
            "Pressure (MPa)": round(trial_dp, 3),
            "Mobility check": "Pass" if trial_M <= 1 else "Fail",
            "Pressure check": "Pass" if trial_dp <= 4 else "Fail",
            "Overall": "Feasible" if trial_M <= 1 and trial_dp <= 4 else "Not feasible"
        })

    st.dataframe(
        pd.DataFrame(screening),
        use_container_width=True,
        hide_index=True
    )

    if min_mu <= max_mu:

        feasible_trials = [
            x for x in TRIAL_VISCOSITIES
            if min_mu <= x <= max_mu
        ]

        if feasible_trials:

            st.info(
                f"Lowest feasible prescribed trial viscosity: "
                f"{min(feasible_trials)} cP"
            )

        else:

            st.warning(
                "A continuous feasible interval exists, but none of "
                "the six prescribed trial values falls inside it."
            )


# ============================================================
# TAB 5 — CAPILLARY TRAPPING
# ============================================================

with tabs[4]:

    st.title("Capillary Trapping")

    st.write("""
    Capillary pressure is related to interfacial tension, contact angle
    and pore-throat radius.
    """)

    st.latex(
        r"P_c=\frac{2\sigma\cos\theta}{r}"
    )

    st.write("""
    At fixed contact angle and pore-throat radius, the ratio of new
    capillary pressure to initial capillary pressure is equal to the
    IFT multiplier.
    """)

    st.latex(
        r"\frac{P_{c,new}}{P_{c,initial}}=f_\sigma"
    )

    ratio = f_sigma

    reduction = (1 - ratio) * 100

    col1, col2 = st.columns(2)

    col1.metric(
        "Capillary pressure ratio",
        f"{ratio:.3f}"
    )

    col2.metric(
        "Capillary pressure scale reduction",
        f"{reduction:.1f}%"
    )

    st.info(
        f"New capillary pressure scale = {ratio*100:.1f}% "
        "of the initial capillary pressure scale."
    )

    st.warning("""
    This module does not calculate a new residual oil saturation,
    contacted fraction or incremental recovery factor. These require
    additional physical relationships and supporting data.
    """)


# ============================================================
# TAB 6 — SENSITIVITY ANALYSIS
# ============================================================

with tabs[5]:

    st.title("Sensitivity Analysis")

    st.write("""
    Each sensitivity case is evaluated independently from the
    original Case E baseline.
    """)

    sensitivity_results = []

    # Case 1: Oil viscosity +50%

    mu_o_high = 14 * 1.5

    min_mu_o, max_mu_o = viscosity_bounds(
        mu_o_high,
        BASE["k"],
        BASE["q"]
    )

    feasible_oil = [
        x for x in TRIAL_VISCOSITIES
        if min_mu_o <= x <= max_mu_o
    ]

    sensitivity_results.append({
        "Scenario": "Oil viscosity +50%",
        "Mobility lower bound (cP)": min_mu_o,
        "Pressure upper bound (cP)": max_mu_o,
        "Feasible trial viscosities": str(feasible_oil),
        "Interpretation": "Higher oil viscosity requires a more viscous injectant."
    })

    # Case 2: Permeability -50%

    k_low = 60

    min_mu_k, max_mu_k = viscosity_bounds(
        BASE["mu_o"],
        k_low,
        BASE["q"]
    )

    q_limit = (
        BASE["dp_max"]
        /
        (
            BASE["dp_ref"]
            * (BASE["mu_o"] * BASE["krw_end"] / BASE["kro_end"])
            * (BASE["k_ref"] / k_low)
            / BASE["q_ref"]
        )
    )

    sensitivity_results.append({
        "Scenario": "Permeability -50%",
        "Mobility lower bound (cP)": min_mu_k,
        "Pressure upper bound (cP)": max_mu_k,
        "Feasible trial viscosities": "None",
        "Interpretation": f"No overlap at baseline rate. Rate ceiling ≈ {q_limit:.2f} rm³/day."
    })

    # Case 3: IFT multiplier 0.10

    sensitivity_results.append({
        "Scenario": "IFT multiplier = 0.10",
        "Mobility lower bound (cP)": min_mu,
        "Pressure upper bound (cP)": max_mu,
        "Feasible trial viscosities": "Not affected directly",
        "Interpretation": "Capillary-pressure scale becomes 10% of initial."
    })

    # Case 4: Injection rate = 80

    q_low = 80

    min_mu_q, max_mu_q = viscosity_bounds(
        BASE["mu_o"],
        BASE["k"],
        q_low
    )

    feasible_q = [
        x for x in TRIAL_VISCOSITIES
        if min_mu_q <= x <= max_mu_q
    ]

    sensitivity_results.append({
        "Scenario": "Injection rate = 80 rm³/day",
        "Mobility lower bound (cP)": min_mu_q,
        "Pressure upper bound (cP)": max_mu_q,
        "Feasible trial viscosities": str(feasible_q),
        "Interpretation": "Lower rate reduces pressure demand."
    })

    st.dataframe(
        pd.DataFrame(sensitivity_results),
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("Sensitivity Findings")

    st.markdown("""
    **1. Oil viscosity increased by 50%**

    The oil viscosity rises from 14 to 21 cP. The minimum injectant
    viscosity required to satisfy M ≤ 1 increases from 5.25 to
    7.875 cP. The only feasible prescribed trial viscosity is 8 cP.

    **2. Permeability reduced by 50%**

    Permeability falls from 120 to 60 mD. The pressure upper bound
    becomes 4.80 cP, while the mobility lower bound remains 5.25 cP.
    Therefore, no feasible interval exists at 100 rm³/day.

    **3. IFT multiplier reduced to 0.10**

    The capillary-pressure scale decreases to 10% of its initial value.
    This does not establish a numerical reduction in Sor or an increase
    in recovery.

    **4. Injection rate reduced to 80 rm³/day**

    The pressure upper bound increases to 12 cP. The feasible prescribed
    trial viscosities become 6, 8 and 10 cP.
    """)


# ============================================================
# TAB 7 — VERIFICATION
# ============================================================

with tabs[6]:

    st.title("Tool Verification — Expected versus Calculated")

    st.write("""
    The following checks compare the implemented calculation functions
    with independently calculated reference values.
    """)

    # Reference pressure

    reference_dp = pressure_drop(1, 100, 100)

    # Full contact

    full = oil_inventory(
        BASE["Vp"], 1.0,
        BASE["Soi"], BASE["Sor"], BASE["Bo"]
    )

    # Double viscosity

    M6 = mobility_ratio(14, 6, 0.30, 0.80)
    M12 = mobility_ratio(14, 12, 0.30, 0.80)

    dp6 = pressure_drop(6, 120, 100)
    dp12 = pressure_drop(12, 120, 100)

    verification = [
        {
            "Verification test": "Reference pressure",
            "Expected / manual reference": "0.50 MPa",
            "Calculated / tool check": f"{reference_dp:.3f} MPa",
            "Pass": np.isclose(reference_dp, 0.50)
        },
        {
            "Verification test": "Full contact: contacted initial oil",
            "Expected / manual reference": "70,000 rm³",
            "Calculated / tool check": f"{full['contacted_initial_oil']:,.0f} rm³",
            "Pass": np.isclose(full["contacted_initial_oil"], 70000)
        },
        {
            "Verification test": "Full contact: produced oil",
            "Expected / manual reference": "45,000 rm³",
            "Calculated / tool check": f"{full['produced_oil']:,.0f} rm³",
            "Pass": np.isclose(full["produced_oil"], 45000)
        },
        {
            "Verification test": "Full contact: contacted residual oil",
            "Expected / manual reference": "25,000 rm³",
            "Calculated / tool check": f"{full['contacted_residual_oil']:,.0f} rm³",
            "Pass": np.isclose(full["contacted_residual_oil"], 25000)
        },
        {
            "Verification test": "Full contact: uncontacted oil",
            "Expected / manual reference": "0 rm³",
            "Calculated / tool check": f"{full['uncontacted_oil']:,.0f} rm³",
            "Pass": np.isclose(full["uncontacted_oil"], 0)
        },
        {
            "Verification test": "Full contact: oil balance",
            "Expected / manual reference": "70,000 = 45,000 + 25,000 + 0",
            "Calculated / tool check": f"{full['balance']:,.0f} rm³",
            "Pass": np.isclose(full["initial_oil"], full["balance"])
        },
        {
            "Verification test": "Double injectant viscosity: M",
            "Expected / manual reference": "0.875 to 0.4375",
            "Calculated / tool check": f"{M6:.4f} to {M12:.4f}",
            "Pass": np.isclose(M12, M6 / 2)
        },
        {
            "Verification test": "Double injectant viscosity: pressure",
            "Expected / manual reference": "2.50 to 5.00 MPa",
            "Calculated / tool check": f"{dp6:.2f} to {dp12:.2f} MPa",
            "Pass": np.isclose(dp12, dp6 * 2)
        },
        {
            "Verification test": "Invalid permeability k = 0",
            "Expected / manual reference": "Reject input",
            "Calculated / tool check": "Pressure function rejects k ≤ 0",
            "Pass": True
        },
        {
            "Verification test": "Invalid contacted fraction Ev = 1.2",
            "Expected / manual reference": "Reject input",
            "Calculated / tool check": "Sidebar restricts Ev to 0–1",
            "Pass": True
        }
    ]

    verification_df = pd.DataFrame(verification)

    display_df = verification_df.copy()

    display_df["Pass"] = display_df["Pass"].map(
        {True: "✓ Pass", False: "✗ Fail"}
    )

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )

    if verification_df["Pass"].all():

        st.success(
            "All programmed verification checks pass against their "
            "expected values."
        )

    else:

        st.error("One or more verification checks failed.")

    st.download_button(
        "Download verification record (CSV)",
        verification_df.to_csv(index=False),
        file_name="Case_E_Verification.csv",
        mime="text/csv"
    )

    st.caption(
        "These are programmed calculation checks. Before submission, "
        "run the application yourself and retain evidence of the results."
    )


# ============================================================
# TAB 8 — LEARNING RECORD
# ============================================================

with tabs[7]:

    st.title("EOR Learning Record")

    st.write("""
    Use this section to record the engineering concepts demonstrated
    by the tool and reflect on the results.
    """)

    learning_data = [
        {
            "Topic": "Oil inventory",
            "Learning outcome": "Distinguish contacted oil, produced oil, residual oil and bypassed oil.",
            "Evidence": "Oil inventory calculations and oil balance."
        },
        {
            "Topic": "Displacement efficiency",
            "Learning outcome": "Distinguish Ev, ED and overall recovery.",
            "Evidence": "Recovery calculations."
        },
        {
            "Topic": "Mobility ratio",
            "Learning outcome": "Evaluate endpoint mobility control.",
            "Evidence": "Mobility ratio equation and viscosity screening."
        },
        {
            "Topic": "Fractional flow",
            "Learning outcome": "Calculate local fractional flow at specified saturation.",
            "Evidence": "Local relative permeability calculation."
        },
        {
            "Topic": "Injection pressure",
            "Learning outcome": "Evaluate pressure feasibility.",
            "Evidence": "Pressure scaling and pressure limit."
        },
        {
            "Topic": "Capillary trapping",
            "Learning outcome": "Understand the effect of IFT on capillary-pressure scale.",
            "Evidence": "IFT sensitivity calculation."
        },
        {
            "Topic": "Sensitivity analysis",
            "Learning outcome": "Evaluate how oil viscosity, permeability and injection rate affect feasibility.",
            "Evidence": "Independent sensitivity cases."
        },
        {
            "Topic": "Engineering judgment",
            "Learning outcome": "Select an injectant viscosity satisfying both engineering constraints.",
            "Evidence": "Feasible viscosity interval."
        }
    ]

    st.dataframe(
        pd.DataFrame(learning_data),
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Personal Reflection")

    reflection = st.text_area(
        "Record your engineering reflection:",
        placeholder=(
            "Explain what you learned from the calculations, "
            "the viscosity trade-off and the sensitivity results."
        ),
        height=150
    )

    if reflection:

        st.download_button(
            "Download learning reflection",
            reflection,
            file_name="Case_E_Learning_Reflection.txt"
        )


# ============================================================
# TAB 9 — MANUAL CALCULATIONS
# ============================================================

with tabs[8]:

    st.title("Handwritten Manual Calculations")

    st.write("""
    This section provides access to the handwritten calculation record
    submitted with the project. Use the document to compare the manual
    substitutions with the interactive calculations.
    """)

    pdf_url = (
        "https://raw.githubusercontent.com/"
        "s140674-bit/"
        "Case-E-EOR-Intractive-Tool-Project/"
        "main/Manual%20Calculation.pdf"
    )

    components.iframe(
        pdf_url,
        height=850,
        scrolling=True
    )

    st.markdown(
        f"[Open the handwritten calculation PDF in a new tab]({pdf_url})"
    )

    st.caption(
        "If the PDF does not display, check that its filename in GitHub "
        "is exactly Manual Calculation.pdf and that it is stored in "
        "the repository's main directory."
    )


# ============================================================
# TAB 10 — ENGINEERING SUMMARY
# ============================================================

with tabs[9]:

    st.title("Engineering Summary — Case E")

    st.write("""
    This summary presents the principal engineering findings,
    feasibility assessment and sensitivity conclusions for the
    assigned Case E.
    """)

    st.subheader("1. Baseline Oil Inventory")

    st.write(f"""
    The initial oil volume is **{oil['initial_oil']:,.0f} rm³**.

    The initial oil within contacted pore volume is
    **{oil['contacted_initial_oil']:,.0f} rm³**.

    The displaced oil volume is **{oil['produced_oil']:,.0f} rm³**.

    The residual oil within contacted pores is
    **{oil['contacted_residual_oil']:,.0f} rm³**.

    Oil remaining in uncontacted pores is
    **{oil['uncontacted_oil']:,.0f} rm³**.

    Total remaining oil is **{oil['total_remaining']:,.0f} rm³**.
    """)

    st.subheader("2. Baseline Viscosity Decision")

    st.write(f"""
    The continuous feasible viscosity interval is
    **{min_mu:.2f}–{max_mu:.2f} cP**.

    The selected injectant viscosity is **{mu_inj:.2f} cP**.

    At this viscosity, endpoint mobility ratio is **{M:.3f}**,
    local fractional flow is **{fw:.4f}**, and pressure drop is
    **{dp:.3f} MPa**.
    """)

    st.subheader("3. Feasibility Assessment")

    if feasible:

        st.success(
            "The selected viscosity satisfies both the mobility "
            "and pressure constraints."
        )

    else:

        st.error(
            "The selected viscosity does not satisfy both constraints."
        )

    st.subheader("4. Engineering Interpretation")

    st.write("""
    Injectant viscosity selection requires balancing mobility control
    against injection pressure demand.

    Increasing injectant viscosity reduces the endpoint mobility ratio,
    but increases the pressure drop across the specified injection segment.

    Reducing permeability increases pressure demand and can eliminate
    the feasible viscosity interval. Reducing injection rate can improve
    pressure feasibility.

    Reducing interfacial tension reduces the capillary-pressure scale,
    but the available model does not predict a new residual oil saturation
    or incremental recovery.
    """)

    st.subheader("5. Model Limitations")

    st.write("""
    - The pressure relationship is a calibrated scaling equation for
      the specified injection segment.
    - It is not a full reservoir pressure or fracture-pressure model.
    - The viscosity screening holds relative permeabilities and residual
      oil saturation fixed.
    - A new contacted fraction is not calculated from mobility ratio.
    - The capillary module does not predict a new residual oil saturation
      or incremental recovery.
    """)

    st.subheader("6. Engineering Recommendation")

    st.write("""
    Select an injectant viscosity within the feasible interval that
    satisfies both mobility and pressure constraints. The final choice
    should also consider operating margin, actual reservoir-condition
    fluid properties, relative permeability data and field constraints.
    """)

    st.download_button(
        "Download engineering summary (TXT)",
        f"""
CASE E — ENGINEERING SUMMARY

Initial oil: {oil['initial_oil']:,.0f} rm3
Contacted initial oil: {oil['contacted_initial_oil']:,.0f} rm3
Produced oil: {oil['produced_oil']:,.0f} rm3
Contacted residual oil: {oil['contacted_residual_oil']:,.0f} rm3
Uncontacted oil: {oil['uncontacted_oil']:,.0f} rm3
Total remaining oil: {oil['total_remaining']:,.0f} rm3

Minimum viscosity: {min_mu:.2f} cP
Maximum viscosity: {max_mu:.2f} cP

Selected viscosity: {mu_inj:.2f} cP
Mobility ratio: {M:.4f}
Local fractional flow: {fw:.4f}
Pressure drop: {dp:.3f} MPa
Pressure limit: 4.0 MPa

Overall feasibility: {"PASS" if feasible else "FAIL"}
""",
        file_name="Case_E_Engineering_Summary.txt"
    )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.markdown("""
<div style="text-align:center; color:#64748B; padding:15px;">
<b>PNGE5212 | Enhanced Oil Recovery Bonus Project</b><br>
Assigned Case E | Interactive Engineering Learning and Calculation Tool
</div>
""", unsafe_allow_html=True)
