# Planificare și criterii de evaluare

Planul de mai jos transpune reperele S1–S14 din documentele proiectului într-un calendar relativ. Duratele sunt estimate în săptămâni, cu o relație final–început pentru fiecare dependență.

## Activități și CPM

| Cod | Activitate | Depinde de | Durată | Interval timpuriu | Rezervă totală |
| --- | --- | --- | ---: | --- | ---: |
| A | Stabilirea scopului prototipului | — | 1 | S1 | 0 |
| B | Identificarea cerințelor funcționale | A | 1 | S2 | 0 |
| C | Analiza contextului și a riscurilor | A | 1 | S2 | 0 |
| D | Definirea fluxurilor și a livrabilelor | B | 1 | S3 | 0 |
| E | Definirea criteriilor de calitate | C | 1 | S3 | 0 |
| F | Stabilirea KPI-urilor și a cazurilor de test | D, E | 1 | S4 | 0 |
| G | Evaluarea riscurilor și stabilirea măsurilor | D, E | 1 | S4 | 0 |
| H | Corelarea planificării și a dependențelor | F, G | 1 | S5 | 0 |
| I | Arhitectură, model de date și conturi demonstrative | H | 2 | S6–S7 | 0 |
| J | Autentificare, roluri, utilizatori și izolare | I | 1 | S8 | 0 |
| K | Scenarii, inbox și măsurarea reacțiilor | J | 1 | S9 | 0 |
| L | Generare AI, validare și aprobare | J | 2 | S9–S10 | 0 |
| M | Antrenarea, testarea și integrarea scorului ML | J | 2 | S9–S10 | 0 |
| N | Finalizarea instruirii și agregarea raportului | K | 1 | S10 | 0 |
| O | Integrarea interfeței și a fluxului complet | L, M, N | 2 | S11–S12 | 0 |
| P | Teste de acceptare și retestare | O | 1 | S13 | 0 |
| Q | Documentație și demonstrație | P | 1 | S14 | 0 |

În calculul CPM, începutul timpuriu este maximul finalurilor predecesorilor. Parcurgerea inversă pornește de la finalul săptămânii S14. Drumurile `A–B–D–F–H–I–J–K–N–O–P–Q` și `A–C–E–G–H–I–J–L–O–P–Q` au câte 14 săptămâni. Ramura `J–M–O` are aceeași durată ca ramura `J–L–O` și contribuie la alte drumuri critice.

## Gantt

| Cod | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | S11 | S12 | S13 | S14 |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| A | ■ | | | | | | | | | | | | | |
| B, C | | ■ | | | | | | | | | | | | |
| D, E | | | ■ | | | | | | | | | | | |
| F, G | | | | ■ | | | | | | | | | | |
| H | | | | | ■ | | | | | | | | | |
| I | | | | | | ■ | ■ | | | | | | | |
| J | | | | | | | | ■ | | | | | | |
| K | | | | | | | | | ■ | | | | | |
| L, M | | | | | | | | | ■ | ■ | | | | |
| N | | | | | | | | | | ■ | | | | |
| O | | | | | | | | | | | ■ | ■ | | |
| P | | | | | | | | | | | | | ■ | |
| Q | | | | | | | | | | | | | | ■ |

## KPI-uri pentru prototip

| KPI | Țintă | Măsurare |
| --- | --- | --- |
| Acoperirea funcțională | Cel puțin 15 cazuri executate, cu toate testele critice trecute | Suita de acceptare |
| Acoperirea instruirii | 3 scenarii demonstrative și 3 module cu chestionar verificat | Lansare în inbox și punctaj salvat pentru fiecare modul |
| Funcționarea celor două componente AI | Generare validă pe 3 teme în testul local și ROC AUC peste 0,60 pe setul sintetic separat | Execuția cu Ollama și comanda `eval-risk` |
| Izolarea companiilor | Zero accesări reușite ale resurselor străine în testele prevăzute | Teste de rol, acces direct după ID, chei externe și raport |

## Riscuri de proiect

| Risc | Probabilitate / impact | Măsură și probă |
| --- | --- | --- |
| Acces la datele celeilalte companii | Medie / ridicat | Filtre pe companie și utilizator, chei externe compuse, teste directe de acces |
| Text AI nepotrivit sau serviciu indisponibil | Medie / ridicat | Verificare automată, aprobare explicită și scenarii demonstrative disponibile. Teste cu conținut respins și serviciu indisponibil |
| Scor calculat fără istoric | Ridicată / mediu | Prag de eligibilitate bazat pe reacții și mesaj vizibil pentru istoric insuficient |
| Numărarea multiplă a rezultatelor | Medie / mediu | Chei unice, actualizări condiționate și teste cu cereri repetate |
