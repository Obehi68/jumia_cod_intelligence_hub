# Jumia Nigeria COD Intelligence Hub

A functional Streamlit prototype for analysing cash-on-delivery (COD) delivery performance using synthetic order-level data.

## What's included
- Interactive performance dashboard with date, zone, courier, payment and status filters
- Order-level transparent rule-based review indicators and recommended actions
- Intervention economics simulator
- Data quality and service/fairness monitoring
- CSV upload and filtered CSV export
- Synthetic Nigerian e-commerce sample dataset (`data/sample_orders.csv`)

## Important limitations
This is a demonstration prototype, not a Jumia production system. The dataset is simulated and does not represent Jumia's actual Nigerian operations. The rule indicator is not a trained model, probability, or validated prediction. COD status does not add risk points. The app must not automatically cancel orders, restrict COD access, or penalise customers.

## Run locally
1. Install Python 3.10 or later.
2. Open a terminal in this folder.
3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the app:

   ```bash
   streamlit run app.py
   ```

5. Open the local URL shown in the terminal (usually `http://localhost:8501`).

## CSV upload schema
The uploaded CSV must contain these columns:

| Column | Type / accepted values |
|---|---|
| Order_ID | Unique anonymised order reference |
| Order_Date | Date, preferably YYYY-MM-DD |
| Payment_Method | COD / Prepaid |
| Order_Value_NGN | Numeric NGN amount |
| Delivery_Zone | Coarse delivery zone |
| Zone_Type | Urban / Peri-urban / Rural |
| Address_Valid | true/false, yes/no, 1/0 |
| Customer_Confirmed | true/false, yes/no, 1/0 |
| Courier_ID | Anonymised courier identifier |
| Delivery_Attempts | Integer |
| Failure_Reason | Standardised reason or None |
| Delivery_Status | Delivered / Failed / Customer refused |
| Delivery_Cost_NGN | Numeric NGN amount |
| Redelivery_Cost_NGN | Numeric NGN amount |
| Intervention_Cost_NGN | Numeric NGN amount |

Do not upload names, phone numbers, full addresses, account details or other direct identifiers. Use anonymised order IDs and coarse zones.

## Analytical definitions
- Successful delivery rate = orders with `Delivery_Status == Delivered` / all filtered orders.
- First-attempt delivery rate = Delivered orders with one recorded attempt / all filtered orders.
- Failed/refused rate = Failed or Customer refused / all filtered orders.
- Redelivery rate = orders with more than one attempt / all filtered orders.
- Rule indicator = 25 points for each observed rule trigger, capped at 90. This is a prioritisation aid only, not a calibrated risk score.
- Net benefit simulator = (targeted orders × baseline failure rate × share of failures prevented × avoidable cost per prevented failure) − (targeted orders × intervention cost per order + fixed pilot cost).

## Recommended next development steps
1. Replace synthetic data with a properly anonymised, quality-checked sample when authorised.
2. Agree operational definitions and standardise failure reason codes with Operations.
3. Validate all KPI calculations against trusted source reports.
4. Run a controlled pilot and compare intervention outcomes with a control group.
5. Only consider predictive ML if reliable Nigerian order-level data demonstrates incremental value over simple rules, with fairness and privacy checks.
