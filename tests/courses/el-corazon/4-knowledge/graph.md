# El corazón: mapa de las ideas

- Flecha: primero esto, después aquello
- Línea de puntos: fáciles de confundir
- Línea gruesa: se usan juntos
- Caja discontinua: viene de otro módulo

## Módulo 1: Las partes del corazón

```mermaid
flowchart LR
  k1["El corazón"]
  k2["El lado derecho"]
  k3["El lado izquierdo"]
  k4["Las aurículas"]
  k5["Los ventrículos"]
  k6["Las válvulas"]
  k7["Válvula tricúspide"]
  k8["Válvula mitral"]
  k9["Válvulas pulmonar y aórtica"]
  k10["El tabique"]
  k11["Las venas cavas"]
  k12["La arteria pulmonar"]
  k13["Las venas pulmonares"]
  k14["La aorta"]
  k1 --> k2
  k1 --> k3
  k1 --> k4
  k1 --> k5
  k4 --> k6
  k5 --> k6
  k6 --> k7
  k2 --> k7
  k6 --> k8
  k3 --> k8
  k6 --> k9
  k2 --> k10
  k3 --> k10
  k4 --> k11
  k2 --> k11
  k5 --> k12
  k2 --> k12
  k4 --> k13
  k3 --> k13
  k5 --> k14
  k3 --> k14
  k2 -.- k3
  k4 -.- k5
  k7 -.- k8
  k11 -.- k13
  k12 -.- k14
  classDef before stroke-dasharray: 5 4
```

## Módulo 2: El camino de la sangre

```mermaid
flowchart LR
  k15["Sangre con poco oxígeno"]
  k16["Circulación pulmonar"]
  k17["Oxígeno en los pulmones"]
  k18["Sangre con mucho oxígeno"]
  k19["Circulación mayor"]
  k20["El circuito completo"]
  k1(["El corazón"]):::before
  k12(["La arteria pulmonar"]):::before
  k14(["La aorta"]):::before
  k1 --> k15
  k15 --> k16
  k12 --> k16
  k16 --> k17
  k17 --> k18
  k18 --> k19
  k14 --> k19
  k19 --> k20
  k15 -.- k18
  k16 -.- k19
  classDef before stroke-dasharray: 5 4
```

## Módulo 3: El latido

```mermaid
flowchart LR
  k21["La sístole"]
  k22["La diástole"]
  k23["El latido"]
  k24["El pulso"]
  k25["La frecuencia cardíaca"]
  k5(["Los ventrículos"]):::before
  k14(["La aorta"]):::before
  k5 --> k21
  k5 --> k22
  k21 --> k23
  k22 --> k23
  k23 --> k24
  k14 --> k24
  k24 --> k25
  k21 -.- k22
  classDef before stroke-dasharray: 5 4
```
