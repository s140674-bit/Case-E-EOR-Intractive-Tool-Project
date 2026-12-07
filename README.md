Case E — EOR Engineering Tool

PNGE5212 | Secondary and Enhanced Oil Recovery

1. Project Overview

The Case E EOR Engineering Tool is an interactive educational and engineering application developed using Python and Streamlit.

The application evaluates oil inventory, displacement efficiency, mobility ratio, local fractional flow, injection pressure, and capillary-pressure scaling. It also investigates the effects of changing reservoir and injection conditions on the feasibility of injectant viscosity selection.

The tool combines engineering calculations, interactive visualizations, sensitivity analysis, manual calculations, and engineering interpretations.

2. Project Files

The repository contains the following files:

* streamlit_app.py — Main Streamlit application, including calculation logic and interactive visualizations.
* requirements.txt — Required Python libraries.
* pyproject.toml — Project configuration and dependencies.
* Mannual Calculation.pdf — Scanned handwritten manual calculations.

3. Hosted Application

The application is deployed using Streamlit Community Cloud and connected to GitHub.

Application: https://case-e-eor-tool.streamlit.app/

4. Installation and Running Instructions

Requirements

* Python 3.10 or later.
* Internet connection for installing the required libraries.
* A web browser.

Run Locally

1. Download or clone the GitHub repository.
2. Ensure all project files are located in the same directory.
3. Open a terminal in the project directory.
4. Install the required dependencies:

pip install -r requirements.txt

5. Launch the application:

streamlit run streamlit_app.py

6. Open the local URL displayed in the terminal to access the application.

5. Application Structure

The application is organized into the following sections:

1. Concept Map: Explains the four main EOR concepts and their scientific relationships.
2. Oil Inventory: Calculates initial oil, produced oil, contacted residual oil, bypassed oil, and overall recovery.
3. Mobility and Fractional Flow: Evaluates endpoint mobility ratio and local water fractional flow.
4. Injection Pressure: Calculates pressure drop and determines the feasible injectant-viscosity interval.
5. Capillary Trapping: Evaluates the effect of interfacial tension on the capillary-pressure scale.
6. Sensitivity Analysis: Investigates changes in oil viscosity, permeability, injection rate, and interfacial tension.
7. Verification: Provides expected results for checking the computational calculations.
8. Learning Record: Documents predictions, comparisons, engineering reflections, and conclusions.
9. Manual Calculations: Displays the original handwritten calculations.
10. Engineering Summary: Presents the main results and engineering conclusions.
11. Run Guide: Provides application instructions and model limitations.

6. Model Scope and Assumptions

The application is an engineering screening and learning tool, not a full reservoir simulator.

The calculations follow the assumptions and limitations defined in the project brief:

* The oil inventory calculation distinguishes contacted and uncontacted pore volumes.
* The viscosity screening uses fixed relative permeabilities, interfacial tension, wettability, and residual oil saturation.
* The pressure calculation applies only to the specified injection segment.
* The capillary module evaluates the change in capillary-pressure scale at fixed pore-throat radius and contact angle.
* A reduction in capillary pressure is not automatically interpreted as an equivalent reduction in residual oil saturation or an increase in recovery.
* The mobility criterion and pressure constraint are evaluated together to identify feasible injectant viscosities.

7. Verification and Validation

The calculated results should be compared against the independent handwritten calculations.

Verification includes:

* Reference pressure calculation.
* Full-contact oil inventory calculation.
* Injectant-viscosity response.
* Invalid permeability input.
* Invalid contacted-fraction input.
* Oil material-balance closure.

Actual observations should be recorded after running each verification test.

8. Important Engineering Limitations

The pressure relationship is calibrated to the specified reference conditions and represents the selected injection segment only. It should not be interpreted as the complete reservoir pressure drop, bottom-hole pressure, or fracture pressure.

The capillary-pressure calculation provides a scaling relationship only. It does not independently predict residual oil saturation, displacement efficiency, sweep efficiency, or incremental oil recovery.

Additional reservoir-condition fluid properties, relative-permeability data, coreflood measurements, and pressure information would be required for a more detailed engineering assessment.

9. Before Submission

Before submitting the project:

1. Open the hosted application and test every section.
2. Compare the displayed numerical results with the handwritten calculations.
3. Complete all verification tests.
4. Save screenshots of the actual application outputs.
5. Confirm that the handwritten PDF is displayed correctly.
6. Review the engineering summary and learning record.
7. Ensure that all conclusions reflect the calculated results and stated model limitations.

⸻

PNGE5212 — Enhanced Oil Recovery Bonus Project
Assigned Case: E
