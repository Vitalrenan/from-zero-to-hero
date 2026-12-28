---
source: S02
file: savings.xlsx
language: en
fingerprint: 3932fa46c5927d62
---

## S02-sheet-Savings · Savings
Savings with compound interest
- Starting amount: 1000
- Interest rate: 10%
| Year | Start | Interest | End |
|---|---|---|---|
| 1 | 1000 | 100 | 1100 |
| 2 | 1100 | 110 | 1210 |
| 3 | 1210 | 121 | 1331 |
| 4 | 1331 | 133.1 | 1464.1 |
| 5 | 1464.1 | 146.41 | 1610.51 |
- Formula: Start (row 7) = Starting amount
- Formula: Start (rows 8 to 11) = End (1 row above)
- Formula: Interest = Start * Interest rate
- Formula: End = Start + Interest
- Total interest: 610.51 (= SUM(Interest))
- Chart (bars): Savings at the end of the year: 1 = 1100, 2 = 1210, 3 = 1331, 4 = 1464.1, 5 = 1610.51

## S02-sheet-Loans · Loans
| Loan | You get | Kind | Rate | Periods | You pay back |
|---|---|---|---|---|---|
| A | 10000 | simple, by year | 12% | 2 | 12400 |
| B | 10000 | compound, by year | 12% | 2 | 12544 |
| C | 10000 | compound, by month | 1% | 24 | 12697.35 |
- Formula: You pay back (row 2) = You get * (1 + Rate * Periods)
- Formula: You pay back (rows 3 to 4) = You get * (1 + Rate)^Periods
