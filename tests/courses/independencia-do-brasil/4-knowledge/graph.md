# Independência do Brasil: mapa das ideias

- Seta: primeiro isto, depois aquilo
- Linha pontilhada: fáceis de confundir
- Linha grossa: usados juntos
- Caixa tracejada: vem de outro módulo

## Módulo 1: A corte no Brasil

```mermaid
flowchart LR
  k1["Bloqueio Continental"]
  k2["A decisão de partir"]
  k3["A chegada em 1808"]
  k4["Abertura dos portos"]
  k5["O papel da Inglaterra"]
  k6["O Rio, sede da corte"]
  k7["Novas instituições"]
  k8["Fábricas permitidas"]
  k9["A vida no Rio muda"]
  k10["O custo da corte"]
  k11["Reino Unido em 1815"]
  k12["D. João VI"]
  k13["Revolução Pernambucana"]
  k14["Quase um país"]
  k15(["Revolução do Porto"]):::before
  k17(["D. Pedro, o regente"]):::before
  k1 --> k2
  k2 --> k3
  k3 --> k4
  k4 --> k5
  k3 --> k6
  k6 --> k7
  k3 --> k8
  k6 --> k9
  k6 --> k10
  k6 --> k11
  k11 --> k12
  k10 --> k13
  k11 --> k14
  k4 --> k14
  k12 -.- k17
  k13 -.- k15
  classDef before stroke-dasharray: 5 4
```

## Módulo 2: O caminho até 1822

```mermaid
flowchart LR
  k15["Revolução do Porto"]
  k16["A volta do rei"]
  k17["D. Pedro, o regente"]
  k18["As ordens de Lisboa"]
  k19["O Dia do Fico"]
  k20["7 de setembro"]
  k11(["Reino Unido em 1815"]):::before
  k12(["D. João VI"]):::before
  k13(["Revolução Pernambucana"]):::before
  k11 --> k15
  k15 --> k16
  k12 --> k16
  k16 --> k17
  k17 --> k18
  k18 --> k19
  k19 --> k20
  k12 -.- k17
  k13 -.- k15
  k19 -.- k20
  classDef before stroke-dasharray: 5 4
```

## Módulo 3: Um novo império

```mermaid
flowchart LR
  k21["D. Pedro I, imperador"]
  k22["Guerras de independência"]
  k23["Constituição de 1824"]
  k24["O reconhecimento em 1825"]
  k25["O que não mudou"]
  k20(["7 de setembro"]):::before
  k20 --> k21
  k20 --> k22
  k21 --> k23
  k22 --> k24
  k23 --> k25
  classDef before stroke-dasharray: 5 4
```
