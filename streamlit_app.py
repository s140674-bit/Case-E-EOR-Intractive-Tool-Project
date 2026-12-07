import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Case E | EOR Engineering Tool",
    page_icon="🛢️",
    layout="wide"
)

st.title("🛢️ Enhanced Oil Recovery — Engineering Tool")
st.subheader("PNGE5212 | Assigned Case E")
st.caption("Interactive EOR Learning, Calculation and Viscosity Screening Tool")

# =====================================================
# SIDEBAR: INPUT PARAMETERS
# =====================================================

st.sidebar.title("Case E Input Parameters")

st.sidebar.subheader("Main Reservoir Inputs")

mu_o = st.sidebar.number_input(
    "Oil viscosity (cP)", min_value=0.01, value=14.0
)

k = st.sidebar.number_input(
    "Permeability (mD)", min_value=0.01, value=120.0
)

q = st.sidebar.number_input(
    "Injection rate (reservoir m³/day)", min_value=0.01, value=100.0
)

Ev = st.sidebar.number_input(
    "Contacted fraction", min_value=0.0,
    max_value=1.0, value=0.65
)

mu_inj = st.sidebar.number_input(
    "Selected injectant viscosity (cP)",
    min_value=0.01, value=6.0
)

f_sigma = st.sidebar.number_input(
    "IFT multiplier", min_value=0.001, value=1.0
)

st.sidebar.divider()
st.sidebar.subheader("Oil Inventory Inputs")

Vp = 100000.0
Soi = 0.70
Sor = 0.25
Bo = 1.20

st.sidebar.write("Pore volume: 100,000 reservoir m³")
st.sidebar.write("Initial oil saturation: 0.70")
st.sidebar.write("Residual oil saturation: 0.25")
st.sidebar.write("Oil FVF: 1.20")

st.sidebar.divider()
st.sidebar.subheader("Relative Permeability Inputs")

krw_end = 0.30
kro_end = 0.80

Sw_local = 0.50
krw_local = 0.10
kro_local = 0.30

mu_w = 1.0

st.sidebar.write("Endpoint krw = 0.30")
st.sidebar.write("Endpoint kro = 0.80")
st.sidebar.write("Local Sw = 0.50")
st.sidebar.write("Local krw = 0.10")
st.sidebar.write("Local kro = 0.30")
st.sidebar.write("Water viscosity = 1 cP")

st.sidebar.divider()
st.sidebar.subheader("Pressure Reference")

dp_ref = 0.50
mu_ref = 1.0
k_ref = 100.0
q_ref = 100.0
dp_limit = 4.0

st.sidebar.write("Reference pressure = 0.50 MPa")
st.sidebar.write("Reference viscosity = 1 cP")
st.sidebar.write("Reference permeability = 100 mD")
st.sidebar.write("Reference rate = 100 m³/day")
st.sidebar.write("Pressure limit = 4.0 MPa")

# =====================================================
# INPUT VALIDATION
# =====================================================

if Sor > Soi:
    st.error("Invalid input: Sor cannot exceed Soi.")
    st.stop()

if any(x <= 0 for x in [
    mu_o, k, q, mu_inj, f_sigma, Vp, Bo,
    mu_w, krw_end, kro_end, krw_local, kro_local
]):
    st.error("Invalid input: physical parameters must be positive.")
    st.stop()

# =====================================================
# CALCULATION FUNCTIONS
# =====================================================

def mobility(mu):
    return (krw_end * mu_o) / (kro_end * mu)


def pressure(mu, permeability=k, rate=q):
    return (
        dp_ref
        * (mu / mu_ref)
        * (k_ref / permeability)
        * (rate / q_ref)
    )


def fractional_flow(mu):
    water_mobility = krw_local / mu
    oil_mobility = kro_local / mu_o

    return water_mobility / (
        water_mobility + oil_mobility
    )


# =====================================================
# OIL INVENTORY CALCULATIONS
# =====================================================

Voi = Vp * Soi

Vop = Vp * Ev * (Soi - Sor)

Vor_contacted = Vp * Ev * Sor

Vou = Vp * (1 - Ev) * Soi

remaining_oil = Vor_contacted + Vou

Np = Vop / Bo

ED = (Soi - Sor) / Soi

Recovery = Ev * ED

# =====================================================
# MOBILITY AND PRESSURE BOUNDS
# =====================================================

mu_min = (krw_end * mu_o) / kro_end

pressure_coefficient = (
    dp_ref / mu_ref
) * (k_ref / k) * (q / q_ref)

mu_max = dp_limit / pressure_coefficient

feasible_interval = mu_min <= mu_max

trial_viscosities = [1, 2, 4, 6, 8, 10]

trial_results = []

for mu in trial_viscosities:

    M = mobility(mu)
    fw = fractional_flow(mu)
    dp = pressure(mu)

    trial_results.append({
        "Viscosity (cP)": mu,
        "Mobility Ratio": M,
        "Local fw": fw,
        "Pressure Drop (MPa)": dp,
        "Mobility Check": "Pass" if M <= 1 else "Fail",
        "Pressure Check": "Pass" if dp <= 4 else "Fail",
        "Overall": "Feasible"
        if M <= 1 and dp <= 4 else "Not Feasible"
    })

df = pd.DataFrame(trial_results)

# =====================================================
# NAVIGATION
# =====================================================

tabs = st.tabs([
    "Concept Map",
    "Oil Inventory",
    "Mobility & Fractional Flow",
    "Injection Pressure",
    "Capillary Trapping",
    "Sensitivity Analysis",
    "Verification",
    "Learning Record"
])

# =====================================================
# TAB 1: CONCEPT MAP
# =====================================================

with tabs[0]:

    st.header("EOR Concept Map")

    st.markdown("""
    This tool connects four important concepts in enhanced
    oil recovery.

    ### 1. Oil Inventory and Recovery
    Determines produced oil, contacted residual oil and
    bypassed oil.

    ### 2. Mobility and Fractional Flow
    Evaluates displacement mobility and local water fractional flow.

    ### 3. Injection Pressure
    Determines whether the selected injectant viscosity satisfies
    the specified pressure constraint.

    ### 4. Capillary Trapping
    Evaluates the effect of interfacial tension on the
    capillary-pressure scale.
    """)

    st.divider()

    st.subheader("Scientific Connections")

    st.info("""
    **Connection 1: Mobility → Injection Pressure**

    Increasing injectant viscosity reduces endpoint mobility ratio
    but increases pressure drop at fixed injection rate.
    """)

    st.info("""
    **Connection 2: Oil Inventory → Mobility**

    Improved mobility control may help contact bypassed oil.
    However, mobility ratio alone does not calculate a new
    contacted fraction.
    """)

    st.info("""
    **Connection 3: Capillary Trapping → Oil Inventory**

    Reducing interfacial tension decreases capillary-pressure scale.
    This does not directly predict residual oil saturation or
    incremental recovery.
    """)

    st.info("""
    **Connection 4: Pressure → Mobility**

    The mobility criterion establishes the minimum viscosity,
    while the pressure constraint establishes the maximum viscosity.
    """)

# =====================================================
# TAB 2: OIL INVENTORY
# =====================================================

with tabs[1]:

    st.header("Oil Inventory and Recovery")

    st.latex(
        r"V_{oi}=V_pS_{oi}"
    )

    st.latex(
        r"V_{op}=V_pE_v(S_{oi}-S_{or})"
    )

    st.latex(
        r"V_{or,c}=V_pE_vS_{or}"
    )

    st.latex(
        r"V_{ou}=V_p(1-E_v)S_{oi}"
    )

    inventory = pd.DataFrame({
        "Parameter": [
            "Initial Oil",
            "Produced Oil",
            "Residual Oil in Contacted Pores",
            "Oil in Uncontacted Pores",
            "Total Remaining Oil",
            "Stock Tank Oil Produced",
            "Displacement Efficiency",
            "Overall Recovery"
        ],

        "Value": [
            Voi,
            Vop,
            Vor_contacted,
            Vou,
            remaining_oil,
            Np,
            ED * 100,
            Recovery * 100
        ]
    })

    st.dataframe(
        inventory,
        use_container_width=True,
        hide_index=True
    )

    st.success(
        f"Oil balance closure: {Voi:,.2f} = "
        f"{Vop + Vor_contacted + Vou:,.2f} reservoir m³"
    )

    st.subheader("Engineering Interpretation")

    st.write(
        "Uncontacted oil represents bypassed oil, whereas "
        "residual oil remains within contacted pores."
    )

# =====================================================
# TAB 3: MOBILITY AND FRACTIONAL FLOW
# =====================================================

with tabs[2]:

    st.header("Mobility and Fractional Flow")

    st.latex(
        r"M=\\frac{k_{rw,end}\\mu_o}"
        r"{k_{ro,end}\\mu_{inj}}"
    )

    st.latex(
        r"f_w=\\frac{k_{rw}^*/\\mu_{inj}}"
        r"{k_{rw}^*/\\mu_{inj}+k_{ro}^*/\\mu_o}"
    )

    M_selected = mobility(mu_inj)

    fw_selected = fractional_flow(mu_inj)

    c1, c2 = st.columns(2)

    c1.metric(
        "Selected Mobility Ratio",
        f"{M_selected:.4f}"
    )

    c2.metric(
        "Selected Local Fractional Flow",
        f"{fw_selected:.4f}"
    )

    st.metric(
        "Minimum Injectant Viscosity",
        f"{mu_min:.3f} cP"
    )

    st.subheader("Six Viscosity Trials")

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

# =====================================================
# TAB 4: INJECTION PRESSURE
# =====================================================

with tabs[3]:

    st.header("Injection Pressure and Feasibility")

    st.latex(
        r"\\Delta p=\\Delta p_{ref}"
        r"\\left(\\frac{\\mu_{inj}}{\\mu_{ref}}\\right)"
        r"\\left(\\frac{k_{ref}}{k}\\right)"
        r"\\left(\\frac{q}{q_{ref}}\\right)"
    )

    dp_selected = pressure(mu_inj)

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Pressure Drop",
        f"{dp_selected:.3f} MPa"
    )

    c2.metric(
        "Pressure Margin",
        f"{dp_limit - dp_selected:.3f} MPa"
    )

    c3.metric(
        "Maximum Viscosity",
        f"{mu_max:.3f} cP"
    )

    if feasible_interval:

        st.success(
            f"Feasible viscosity interval: "
            f"{mu_min:.3f} – {mu_max:.3f} cP"
        )

    else:

        st.error(
            "No feasible viscosity interval exists "
            "under the current conditions."
        )

    feasible_trials = df[
        df["Overall"] == "Feasible"
    ]

    st.subheader("Feasible Trial Values")

    st.write(
        feasible_trials["Viscosity (cP)"].tolist()
    )

    # Interactive plot

    viscosity_range = np.linspace(0.5, 15, 150)

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=viscosity_range,
            y=[mobility(x) for x in viscosity_range],
            name="Mobility Ratio"
        )
    )

    fig.add_trace(
        go.Scatter(
            x=viscosity_range,
            y=[pressure(x) for x in viscosity_range],
            name="Pressure Drop (MPa)",
            yaxis="y2"
        )
    )

    fig.add_hline(
        y=1,
        line_dash="dash",
        annotation_text="M = 1"
    )

    fig.add_hline(
        y=4,
        yref="y2",
        line_dash="dash",
        annotation_text="Pressure Limit"
    )

    fig.update_layout(
        title="Injectant Viscosity Screening",
        xaxis_title="Injectant Viscosity (cP)",
        yaxis_title="Mobility Ratio",
        yaxis2=dict(
            title="Pressure Drop (MPa)",
            overlaying="y",
            side="right"
        ),
        height=500
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# =====================================================
# TAB 5: CAPILLARY TRAPPING
# =====================================================

with tabs[4]:

    st.header("Capillary Trapping")

    st.latex(
        r"P_c=\\frac{2\\sigma\\cos\\theta}{r}"
    )

    st.latex(
        r"\\frac{P_{c,new}}{P_{c,initial}}=f_\\sigma"
    )

    st.metric(
        "Capillary Pressure Ratio",
        f"{f_sigma:.3f}"
    )

    st.metric(
        "Capillary Pressure Scale Reduction",
        f"{(1-f_sigma)*100:.1f}%"
    )

    st.warning(
        "This calculation does not predict a new residual "
        "oil saturation, contacted fraction or incremental recovery."
    )

# =====================================================
# TAB 6: SENSITIVITY ANALYSIS
# =====================================================

with tabs[5]:

    st.header("Sensitivity Analysis")

    st.subheader("Oil Viscosity Increased by 50%")

    oil_mu = 21

    oil_min = 0.30 * oil_mu / 0.80

    st.write(
        f"New minimum viscosity: {oil_min:.3f} cP"
    )

    st.write(
        "Feasible interval: 7.875 – 9.600 cP"
    )

    st.write(
        "Feasible tested viscosity: 8 cP"
    )

    st.divider()

    st.subheader("Permeability Reduced by 50%")

    low_k = 60

    low_k_max = 4 / (
        0.50 * 100 / low_k
    )

    st.write(
        f"Maximum viscosity from pressure: "
        f"{low_k_max:.3f} cP"
    )

    st.write(
        "No feasible viscosity interval exists "
        "at the original injection rate."
    )

    st.divider()

    st.subheader("Low-Permeability Rate Ceiling")

    q_max = (
        4 / (
            0.50 * 5.25 * 100 / 60 / 100
        )
    )

    st.metric(
        "Maximum Injection Rate",
        f"{q_max:.2f} reservoir m³/day"
    )

    st.write(
        "At this limit: M = 1 and pressure drop = 4.0 MPa. "
        "There is no remaining pressure margin."
    )

    st.divider()

    st.subheader("IFT Multiplier = 0.10")

    st.write(
        "Capillary-pressure ratio = 0.10, "
        "representing a 90% reduction in the capillary-pressure scale."
    )

    st.divider()

    st.subheader("Own Scenario: Injection Rate = 80 m³/day")

    own_max = 12.0

    st.write(
        f"New pressure upper bound: {own_max:.2f} cP"
    )

    st.write(
        "New feasible interval: 5.25 – 12.00 cP"
    )

    st.write(
        f"At 6 cP, pressure drop = "
        f"{pressure(6, rate=80):.2f} MPa"
    )

# =====================================================
# TAB 7: VERIFICATION
# =====================================================

with tabs[6]:

    st.header("Verification Checks")

    verification = pd.DataFrame({

        "Test": [
            "Reference Pressure",
            "Full Contact",
            "Double Injectant Viscosity",
            "Invalid Permeability",
            "Invalid Contacted Fraction"
        ],

        "Expected Result": [
            "0.50 MPa",
            "Produced oil = 45,000 m³; uncontacted oil = 0",
            "M halves; pressure doubles",
            "Reject k = 0",
            "Reject Ev > 1"
        ]

    })

    st.dataframe(
        verification,
        use_container_width=True,
        hide_index=True
    )

    st.info(
        "These are expected manual results. Record actual "
        "tool observations after running the verification tests."
    )

# =====================================================
# TAB 8: LEARNING RECORD
# =====================================================

with tabs[7]:

    st.header("Learning Record")

    st.subheader("Initial Predictions")

    st.write("""
    1. Higher injectant viscosity should reduce mobility ratio
       but increase pressure drop.

    2. Lower permeability should increase pressure demand
       and narrow the feasible viscosity interval.

    3. Higher contacted fraction should reduce bypassed oil.
    """)

    st.subheader("Six Manual Comparisons")

    comparison = pd.DataFrame({

        "Parameter": [
            "Produced Oil",
            "Baseline M at Water Viscosity",
            "Selected Pressure Drop",
            "Selected Local Fractional Flow",
            "Low-k Rate Ceiling",
            "Capillary Pressure Ratio"
        ],

        "Manual Result": [
            "29,250 reservoir m³",
            "5.250",
            "2.500 MPa",
            "0.4375",
            "91.43 reservoir m³/day",
            "0.10"
        ]

    })

    st.dataframe(
        comparison,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Engineering Reflections")

    st.write("""
    **Reflection 1:**

    Endpoint mobility ratio, local fractional flow and
    overall recovery represent different physical quantities.
    Satisfying the mobility criterion does not directly
    determine local fractional flow or overall recovery.

    **Reflection 2:**

    Increasing injectant viscosity improves mobility control
    but increases injection pressure. Therefore, viscosity
    selection requires balancing both constraints.
    """)

    st.subheader("Engineering Summary")

    st.write(
        f"Case E contains {Voi:,.0f} reservoir m³ of initial oil."
    )

    st.write(
        f"Produced oil: {Vop:,.0f} reservoir m³."
    )

    st.write(
        f"Remaining oil: {remaining_oil:,.0f} reservoir m³."
    )

    st.write(
        f"Feasible viscosity interval: "
        f"{mu_min:.2f} – {mu_max:.2f} cP."
    )

    st.write(
        "Recommended baseline trial: 6 cP, subject to "
        "verification and the stated model limitations."
    )

    st.write("""
    **Limitations:**

    The pressure equation represents the specified injection
    segment rather than the complete reservoir pressure system.
    The capillary calculation does not predict residual oil
    saturation or incremental recovery.

    **Further data required:**

    Reservoir-condition fluid viscosities, representative
    relative-permeability curves, permeability distribution,
    injection geometry, pressure measurements and coreflood tests.
    """)

st.divider()

st.caption(
    "PNGE5212 | EOR Bonus Project | Case E"
)
