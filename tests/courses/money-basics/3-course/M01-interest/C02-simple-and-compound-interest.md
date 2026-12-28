---
class: Simple and compound interest
goal: Compare two offers with different kinds of interest
minutes: 12
---

# Interest on the start

## Simple interest
kt: simple-interest
uses: starting-amount, interest-rate
from: S01-p6
idea: Interest is always calculated on the starting amount.
- 1,000 at 10% a year
- 100 in year 1, 100 in year 2, 100 in year 3
- Every period brings **the same** interest
diagram: bars | start 1,000 | year 1 1,000 + 100 | year 2 1,000 + 200 | year 3 1,000 + 300
more: The starting amount never changes in this calculation. So the interest never changes, too: 10% of 1,000 is 100, every year again.
world: cooking | A restaurant borrows 1,000 for an oven at 10%. Every year the interest is the same 100.

## Total with simple interest
kt: simple-total
uses: period
from: S01-p7
idea: The start, plus the interest of one period for every period.
- One year: 10% of 1,000 = **100**
- 3 years: 3 × 100 = **300**
- Total: 1,000 + 300 = **1,300**
formula: total = start + periods * interest of one period
exercise: simple-total-e1
more: Three steps: calculate the interest of one period, multiply it by the number of periods, add the starting amount. For 1,000 at 10% a year for 3 years: 1,000 + 3 × 100 = 1,300.
world: Formula 1 | A racing team borrows 1,000 at 10% simple interest. After 3 years it pays back 1,300.

done: You can now calculate a total with simple interest.

# Interest on interest

## Compound interest
kt: compound-interest
uses: simple-interest
from: S01-p12, S01-p9, S01-p10, S02-sheet-Savings
idea: You also earn interest on the earlier interest.
- Year 1: 10% of 1,000 = **100**
- Year 2: 10% of 1,100 = **110**
- Year 3: 10% of 1,210 = **121**
diagram: bars | start 1,000 | year 1 1,000 + 100 | year 2 1,100 + 110 | year 3 1,210 + 121
exercise: compound-interest-e1
more: The interest stays in the account, and the next interest is calculated on the new amount. So the interest of the first year earns interest in the second year. In savings.xlsx this goes on for 5 years, up to 1,610.51.
world: Formula 1 | A racing team saves 1,000 at 10% a year. After 3 years it has 1,331.

## Total with compound interest
kt: compound-total
from: S01-p11, S02-sheet-Savings
idea: Multiply by (1 + rate) once for every period.
- 10% more = times **1.10**
- 3 years: 1,000 × 1.10 × 1.10 × 1.10 = **1,331**
- **n** is the number of periods
formula: total = start * (1 + rate)^n | 1,000 * 1.10^3 = 1,331
more: Write the rate as a number: 10% is 0.10, so 1 + rate is 1.10. For 5 years it is 1,000 × 1.10^5 = 1,610.51. That is the last line of savings.xlsx.
world: perfumes | A perfume shop saves 1,000 at 10% a year. After 3 years it has 1,000 × 1.10^3 = 1,331.

## Simple or compound?
kt: simple-or-compound
uses: simple-interest, compound-interest
from: S01-p8, S01-p7, S01-p11
idea: The word is in the contract. Always look for it.
- **Simple:** some short loans between people and companies
- The same 1,000, 10% and 3 years give two results
- 1,300 or **1,331**
diagram: pair | Simple :: on the starting amount :: the same every year :: 1,300 after 3 years | * Compound :: on the new amount :: more every year :: 1,331 after 3 years
exercise: simple-or-compound-e1
more: In one year there is no difference: both give 1,100. From year 2 on, compound interest is more, because the first interest earns interest, too.
world: travelling | Two banks offer money for the same trip at 10%. Ask both: simple or compound?

done: You can now explain why 10% for 3 years is more than 30%.

overview: boxes | Start > Interest > New start
