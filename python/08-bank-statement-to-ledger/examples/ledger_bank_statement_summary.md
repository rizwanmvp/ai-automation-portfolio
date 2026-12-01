# Ledger run summary - bank_statement.csv

| Metric | Value |
|---|---|
| Bank lines processed | 26 |
| Classified by rules | 16 |
| Classified by AI | 8 |
| Sent to Review Queue (suspense) | 2 |
| Journal lines (2 per bank line + opening) | 54 |
| Trial balance Dr / Cr (PKR) | 3,100,492.33 / 3,100,492.33 |
| Trial balance check | BALANCED |
| Opening / closing balance (PKR) | 1,250,000.00 / 2,030,101.73 |
| Statement reconciliation | 1 mismatch(es) |

## Balance mismatches

| Row | Description | Expected | Stated | Difference |
|---|---|---:|---:|---:|
| 13 | POS SOCIALREACH ADS IE | 1,880,855.75 | 1,880,585.75 | -270.00 |

## Review queue

| Row | Description | Amount (PKR) | AI suggestion | Reason |
|---|---|---:|---|---|
| 8 | ATM CASH WDL GULBERG BR | 25,000.00 | Owner's Drawings | Low confidence (0.45): Cash withdrawal; purpose unknown |
| 16 | CHQ 004519 PAID - CASH | 50,000.00 | Owner's Drawings | Low confidence (0.38): Cheque encashed for cash; purpose unknown |

## Classification detail

| Row | Description | In/Out | Amount (PKR) | Account head | Source | Confidence |
|---|---|---|---:|---|---|---:|
| 1 | IBFT IN FROM BLUEHAVEN TEXTILES INV-1041 | In | 450,000.00 | Service Revenue | rule | 1.00 |
| 2 | RENT OCT-26 SKYLINE ESTATES | Out | 120,000.00 | Office Rent | rule | 1.00 |
| 3 | METROPOWER ELEC BILL REF 88213 | Out | 18,450.50 | Utilities | rule | 1.00 |
| 4 | SMS ALERT CHARGES Q3 | Out | 150.00 | Bank Charges | rule | 1.00 |
| 5 | FIBERLINK INTERNET OCT-26 | Out | 9,999.00 | Internet & Telecom | rule | 1.00 |
| 6 | CHQ DEP 004512 ORCHID FOODS | In | 275,000.00 | Service Revenue | rule | 1.00 |
| 7 | POS CLOUDSUITE WORKSPACE SGP | Out | 14,820.75 | Software Subscriptions | ai | 0.93 |
| 8 | ATM CASH WDL GULBERG BR | Out | 25,000.00 | Suspense – To Be Classified | suspense | 0.45 |
| 9 | FT TO NIMBUS LEGAL ASSOCIATES | Out | 35,000.00 | Professional Fees | ai | 0.88 |
| 10 | POS PETROMAX FUEL STATION | Out | 8,200.00 | Fuel | rule | 1.00 |
| 11 | IBFT IN FROM KESTREL LOGISTICS INV-1043 | In | 180,000.00 | Service Revenue | rule | 1.00 |
| 12 | FED ON CHARGES | Out | 24.00 | Bank Charges | rule | 1.00 |
| 13 | POS SOCIALREACH ADS IE | Out | 42,500.00 | Advertising & Marketing | ai | 0.95 |
| 14 | 1LINK TRF RAFAY STATIONERS | Out | 6,340.00 | Office Supplies | ai | 0.86 |
| 15 | INWARD REMIT SILVERPINE LLC USD 1500 | In | 418,650.00 | Service Revenue | ai | 0.82 |
| 16 | CHQ 004519 PAID - CASH | Out | 50,000.00 | Suspense – To Be Classified | suspense | 0.38 |
| 17 | PAYROLL OCT-26 BATCH 07 | Out | 640,000.00 | Salaries & Wages | rule | 1.00 |
| 18 | WHT CPR PAYMENT PSID 1029384 | Out | 22,500.00 | Withholding Tax Payable | rule | 1.00 |
| 19 | POS RIDEGO TRIPS | Out | 3,480.00 | Travel & Conveyance | ai | 0.90 |
| 20 | FT FROM DIRECTOR H MALIK LOAN | In | 300,000.00 | Director's Loan | rule | 1.00 |
| 21 | POS CLOUDHOST SERVERS | Out | 27,300.00 | Software Subscriptions | ai | 0.84 |
| 22 | IBFT IN FROM BLUEHAVEN TEXTILES INV-1046 | In | 225,000.00 | Service Revenue | rule | 1.00 |
| 23 | PRA SALES TAX OCT-26 PSID 77120 | Out | 38,700.00 | Sales Tax Payable (PRA) | rule | 1.00 |
| 24 | POS SPICE ROUTE DINER | Out | 7,650.00 | Meals & Entertainment | ai | 0.80 |
| 25 | PROFIT ON PLS ACCOUNT | In | 1,842.33 | Other Income | rule | 1.00 |
| 26 | WHT ON PROFIT | Out | 276.35 | Advance Tax (WHT Deducted) | rule | 1.00 |
