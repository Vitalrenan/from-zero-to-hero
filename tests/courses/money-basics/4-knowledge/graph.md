# Money basics: map of the ideas

- Arrow: first this, then that
- Dotted line: easy to confuse
- Thick line: used together
- Dashed box: from another module

## Module 1: Interest

```mermaid
flowchart LR
  k1["Percentage of a value"]
  k2["Interest"]
  k3["Starting amount"]
  k4["Interest rate"]
  k5["Period"]
  k6["Simple interest"]
  k7["Total with simple interest"]
  k8["Compound interest"]
  k9["Total with compound interest"]
  k10["Simple or compound?"]
  k11["Rate and time in the same unit"]
  k12["Months and years"]
  k13["Monthly and yearly rate"]
  k14["More time, more interest"]
  k20(["Comparing loans"]):::before
  k1 --> k2
  k2 --> k3
  k2 --> k4
  k2 --> k5
  k3 --> k6
  k4 --> k6
  k6 --> k7
  k6 --> k8
  k8 --> k9
  k7 --> k10
  k9 --> k10
  k4 --> k11
  k5 --> k11
  k5 --> k12
  k11 --> k13
  k12 --> k13
  k9 --> k14
  k6 -.- k8
  k7 -.- k9
  k8 === k11
  k11 === k20
  classDef before stroke-dasharray: 5 4
```

## Module 2: Loans

```mermaid
flowchart LR
  k15["Loan"]
  k16["Total cost of a loan"]
  k17["Fees"]
  k18["Monthly payment"]
  k19["A longer loan costs more"]
  k20["Comparing loans"]
  k2(["Interest"]):::before
  k8(["Compound interest"]):::before
  k11(["Rate and time in the same unit"]):::before
  k14(["More time, more interest"]):::before
  k2 --> k15
  k15 --> k16
  k15 --> k17
  k16 --> k18
  k16 --> k19
  k14 --> k19
  k8 --> k20
  k16 --> k20
  k11 === k20
  classDef before stroke-dasharray: 5 4
```

## Module 3: Saving

```mermaid
flowchart LR
  k21["Savings plan"]
  k22["Savings goal"]
  k23["Saving every month"]
  k24["Inflation"]
  k25["Real gain"]
  k1(["Percentage of a value"]):::before
  k8(["Compound interest"]):::before
  k9(["Total with compound interest"]):::before
  k9 --> k21
  k21 --> k22
  k22 --> k23
  k1 --> k24
  k24 --> k25
  k8 --> k25
  classDef before stroke-dasharray: 5 4
```
