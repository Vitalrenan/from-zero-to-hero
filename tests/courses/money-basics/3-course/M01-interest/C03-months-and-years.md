---
class: Months and years
goal: Compare a rate per month with a rate per year
minutes: 14
---

# The same unit

## Rate and time in the same unit
kt: same-unit
uses: interest-rate, period
from: S01-p13
idea: A rate per month goes with a time in months.
- "1% a month for 2 years" has two units
- First change the time: 2 years = **24 months**
- Then calculate: 24 months at 1%
diagram: boxes | 1% a month, 2 years x> (two units) Total | 1% a month, 24 months > (one unit) * Total
exercise: same-unit-e1
more: It also works the other way: change the rate, and leave the time in years. What counts is that rate and time have the same unit before you calculate.
world: Formula 1 | You never compare laps with minutes. And you never multiply a monthly rate by years.
differs: Laps do not have a fixed number of minutes. A year always has 12 months.

## Months and years
kt: months-in-years
uses: period
from: S01-p13
idea: From years to months: multiply by 12.
- 1 year = **12** months
- Half a year = **6** months
- 2 years = 2 × 12 = **24** months
diagram: table | Years :: Months | half a year :: 6 | 1 year :: 12 | * 2 years :: 24
more: From months to years you divide by 12: 24 months ÷ 12 = 2 years, and 6 months ÷ 12 = half a year.
world: travelling | Half a year on the road is 6 months, so 6 monthly payments.

## Monthly and yearly rate
kt: monthly-rate
uses: same-unit, simple-interest
from: S01-p13
idea: With simple interest, 12% a year is 1% a month.
- Year → month: divide by **12**
- Month → year: multiply by **12**
- Only for **simple** interest
diagram: boxes | 12% a year > (÷ 12) * 1% a month > (× 12) 12% a year
exercise: monthly-rate-e1
more: Why only for simple interest? With compound interest every month also earns interest on the earlier months. So 12 months at 1% give a little more than 12%.
world: cooking | A kitchen gets a machine at 12% simple interest a year. For one month that is 1%.

done: You can now bring a rate and a time to the same unit.

# What time does

## More time, more interest
kt: time-effect
uses: compound-total
from: S01-p14
idea: With compound interest, the last years bring the most.
- 1,000 at 10% a year for 30 years
- Simple interest: **4,000**
- Compound interest: **17,449**
- In the first years both are close
diagram: lines | year :: 0 :: 10 :: 20 :: 30 | Simple :: 1,000 :: 2,000 :: 3,000 :: 4,000 | * Compound :: 1,000 :: 2,594 :: 6,727 :: 17,449
exercise: time-effect-e1
more: Simple interest is a straight line. Compound interest is a curve: after year 10 it goes up faster and faster, because every year starts with a higher amount.
world: Formula 1 | A small gain in every lap looks like nothing at the start. After many laps it is a big gap.
differs: Lap gains only add up. Compound interest also earns on the earlier gains.

done: You can now explain why the last years bring the most.

overview: boxes | Rate and time > (same unit) Calculate > (many periods) * A lot of interest
