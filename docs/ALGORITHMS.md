# Algoritmi de optimizare 2D — Documentație

Acest document explică fiecare algoritm implementat în aplicație, cu ideea de bază, pașii, un exemplu mic și avantajele/dezavantajele.

---

## 0. Ce au în comun toți algoritmii (și cum se folosește stocul de plăci)

Toți cei 4 algoritmi urmează aceiași pași (codul comun este în `cutting/algorithms/base.py`):

1. **Expandare**: o piesă cu cantitatea 3 devine 3 piese separate (`P1_0`, `P1_1`, `P1_2`).
2. **Sortare** descrescătoare — după înălțime (NFDH, FFDH) sau după arie (Guillotine, MaxRects).
3. Fiecare piesă se încearcă pe **plăcile deja începute** (NFDH: doar pe ultima; ceilalți: pe toate, în ordine).
4. Dacă nu încape nicăieri, se ia o **placă nouă din stoc**: primul tip din listă care mai are bucăți și pe care piesa încape.
5. Dacă nu există nicio placă potrivită, piesa ajunge în lista **`unplaced`** (nu se pierde).

Algoritmii diferă doar prin pasul 2 (criteriul de sortare) și prin felul în care așază o piesă pe o placă începută (pasul 3).

### Stocul de plăci

Utilizatorul poate da **mai multe tipuri de plăci** deodată, fiecare cu dimensiuni, cantitate și cost proprii
(ex: un rest de PAL de 1200×800, 1 bucată, plus plăci întregi de 2800×2070, nelimitat). Cantitatea 0 / gol = nelimitat.

- Plăcile se iau **în ordinea din listă** → dacă resturile sunt puse primele, ele sunt consumate întâi.
- O piesă care nu încape pe primul tip (prea mare) trece direct la următorul tip pe care încape.
- O placă se ia din stoc **doar când se pune o piesă pe ea**, deci nu apar niciodată plăci goale.
- Utilizarea și costul se calculează placă cu placă, pentru că plăcile pot avea mărimi și prețuri diferite.

---

### Cum arăți algoritmul la prezentare: „▶ Pas cu pas”

Butonul **▶ Pas cu pas** (din rezultat sau din comparație, pentru fiecare algoritm) arată
exact pașii de mai sus: întâi ordinea pieselor după sortare, apoi, la fiecare pas, unde
ajunge piesa (placa, poziția, dacă e rotită) și când se deschide o placă nouă din stoc.
Pașii se refac din rezultat (`cutting/steps.py`): algoritmii adaugă amplasările în ordinea
în care le fac, deci nu a fost nevoie să-i modificăm. Fiecare placă e desenată o singură dată
cu matplotlib (SVG), iar pagina doar ascunde piesele care n-au fost puse încă.
Săgețile ← → de pe tastatură schimbă pasul. Merge până la 300 de piese.

## 1. NFDH — Next Fit Decreasing Height

### Ideea
Cel mai simplu algoritm de tip „shelf" (raft). Piesele sunt plasate pe rafturi orizontale, unul sub altul. Se menține doar **un singur raft activ** la un moment dat.

### Pași
1. **Sortează** piesele descrescător după înălțime.
2. Creează primul raft pe placă (la y = 0).
3. Pentru fiecare piesă:
   - Dacă încape pe raftul curent (pe lățime) → o plasează acolo.
   - Dacă nu încape → creează un raft nou sub cel curent.
   - Dacă nu încape nici pe un raft nou → trece la o placă nouă din stoc.
   - Dacă e prea mare pentru orice placă → o pune în `unplaced`.

### Exemplu
Placă 100×100, piese: 60×40, 50×40, 30×40

```
Raft 1 (y=0, h=40):  [60×40] [30×40]
Raft 2 (y=40, h=40): [50×40]
```
Utilizare: (60×40 + 30×40 + 50×40) / (100×100) = 56%

### Avantaje
- ✅ Extrem de simplu de implementat
- ✅ Rapid: O(n log n) datorită sortării

### Dezavantaje
- ❌ Utilizare slabă a spațiului (nu se întoarce la rafturi anterioare)
- ❌ Spațiu pierdut în dreapta fiecărui raft

---

## 2. FFDH — First Fit Decreasing Height

### Ideea
Variantă îmbunătățită a NFDH. Diferența: pentru fiecare piesă, caută pe **toate rafturile existente** (nu doar cel curent), și o pune pe **primul în care încape**.

### Pași
1. **Sortează** piesele descrescător după înălțime.
2. Pentru fiecare piesă:
   - Scanează toate rafturile existente și o pune pe primul care are loc.
   - Dacă nu încape pe niciun raft → creează unul nou.
   - Dacă placa e plină → placă nouă din stoc.

### Exemplu
Placă 100×100, piese: 60×40, 50×40, 30×40

```
Raft 1 (y=0, h=40):  [60×40] [30×40]  ← 30×40 se potrivește lângă 60×40!
Raft 2 (y=40, h=40): [50×40]
```
Același rezultat ca NFDH în acest caz, dar cu piese mai variate FFDH găsește soluții mai bune.

### Avantaje
- ✅ Rezultate mai bune decât NFDH
- ✅ Simplu de implementat

### Dezavantaje
- ❌ Tot greedy, nu garantează optimul
- ❌ Puțin mai lent decât NFDH (scanează toate rafturile)

---

## 3. Guillotine — Best Short Side Fit

### Ideea
Algoritm bazat pe **tăieturi guillotine** — tăieturi drepte, de la o margine a plăcii/dreptunghiului la cealaltă. Placa e tratată ca o colecție de dreptunghiuri libere. Când o piesă e plasată, dreptunghiul liber e împărțit în **exact 2** sub-dreptunghiuri printr-o tăietură orizontală sau verticală.

### Pași
1. **Sortează** piesele descrescător după arie.
2. Inițializează placa ca un singur dreptunghi liber.
3. Pentru fiecare piesă:
   - Caută dreptunghiul liber cu cel mai bun fit (**Best Short Side Fit** — minimizează latura scurtă rămasă).
   - Plasează piesa în colțul stânga-sus al dreptunghiului.
   - **Split**: împarte dreptunghiul liber în 2 pe axa cu mai mult spațiu rămas.
4. Dacă piesa nu încape pe niciun dreptunghi → placă nouă din stoc sau `unplaced`.

### Regulă de split (Shorter Remaining Axis)
```
Dacă spațiul rămas pe lățime > spațiul pe înălțime:
  → split vertical (dreptunghiul din dreapta ia toată înălțimea)
Altfel:
  → split orizontal (dreptunghiul de jos ia toată lățimea)
```

### Exemplu
```
Placă 100×100, piesă 60×40:

Split vertical (60 < 40 pe remaining):
┌──────┬────┐         ┌──────┬────┐
│ 60×40│    │         │PIESA │ R1 │
│      │ R1 │   →     │      │40×40│
├──────┤40×40         ├──────┴────┤
│  R2  │    │         │    R2     │
│100×60│    │         │  100×60   │
└──────┴────┘         └───────────┘
```

### Avantaje
- ✅ Tăieturile sunt **realizabile practic** (guillotine)
- ✅ Bun pentru industria mobilei (ferăstrău)

### Dezavantaje
- ❌ Spațiul se fragmentează din cauza tăieturilor drepte
- ❌ Nu folosește spațiul la fel de bine ca MaxRects

---

## 4. MaxRects — Best Short Side Fit

### Ideea
Cel mai avansat algoritm. Menține o listă de **dreptunghiuri maximale libere** care **se pot suprapune** între ele (spre deosebire de Guillotine, unde dreptunghiurile libere nu se suprapun). Când o piesă e plasată, toate dreptunghiurile libere care se intersectează cu ea sunt sparte, iar cele conținute de altele sunt eliminate.

### Pași
1. **Sortează** piesele descrescător după arie.
2. Inițializează placa ca un singur dreptunghi liber.
3. Pentru fiecare piesă:
   - Caută dreptunghiul liber cu **Best Short Side Fit**.
   - Plasează piesa.
   - **Split**: fiecare dreptunghi liber care se intersectează cu piesa e înlocuit cu până la **4** sub-dreptunghiuri maximale.
   - **Prune**: elimină dreptunghiurile complet conținute de altele.

### Exemplu
```
Plasare piesă P (30×20) în dreptunghi liber R (100×80):

Dreptunghiuri maximale rezultate:
R1: dreapta piesei (70×80)  — toată înălțimea
R2: sub piesă (100×60)     — toată lățimea
R3: stânga (0×0 → nu apare)
R4: deasupra (0×0 → nu apare)

R1 și R2 se suprapun! Asta e ok la MaxRects.
```

### Avantaje
- ✅ **Cele mai bune rezultate** dintre algoritmii implementați
- ✅ Utilizare apropiată de optim în multe cazuri practice

### Dezavantaje
- ❌ Mai lent: O(n²) per plasare din cauza split + prune
- ❌ Tăieturile **nu sunt neapărat guillotine** (poate fi o problemă la fabricație)
- ❌ Mai complex de implementat și explicat

---

## 5. Resturi reutilizabile (materialul rămas)

### Ideea
Tot ce nu e piesă pe o placă este „material rămas”. Dar nu tot e deșeu: o bucată de 900×600 mm se poate folosi la comanda următoare, pe când o fâșie de 40 mm se aruncă. Aplicația împarte materialul rămas în:
- **rest reutilizabil** — dreptunghiuri cu **ambele laturi ≥ latura minimă** (setare în pagină, implicit 200 mm);
- **deșeu real** — restul (fâșii înguste, colțuri mici, tăieturile de kerf).

Calculul e separat de algoritmi (`cutting/offcuts.py`), deci se aplică la fel pe rezultatul oricărui algoritm.

### Pași
1. Pe fiecare placă se calculează spațiul liber ca listă de **dreptunghiuri libere maximale** (aceeași idee ca la MaxRects, cod comun în `cutting/geometry.py`). Fiecare piesă e mărită cu kerf pe toate laturile, pentru că între piesă și rest trece pânza.
2. Dintre dreptunghiurile libere cu ambele laturi ≥ latura minimă, se alege **cel mai mare** (după arie).
3. Se scoate din spațiul liber (tot cu kerf în jurul lui) și se repetă pasul 2, până nu mai există niciunul destul de mare.

Astfel resturile nu se suprapun nici cu piesele, nici între ele.

### Exemplu
Placă 1000×600, o piesă 1000×500 sus, latura minimă 200 mm:
- rămâne o fâșie de 1000×100 → latura de 100 < 200 → **deșeu real** (0,1 m²);
- cu latura minimă 100 mm, aceeași fâșie ar fi **rest reutilizabil**.

### De ce contează la comparație
Doi algoritmi pot avea **aceeași utilizare** (aceleași piese pe același număr de plăci), dar unul lasă un rest mare dintr-o bucată, iar celălalt multe fâșii mici. Primul e mai bun: restul se refolosește, deci costul real e mai mic. De aceea comparația afișează și „Rest reutilizabil” / „Deșeu real”, iar la egalitate de cost și plăci „cel mai bun” algoritm e cel cu mai puțin deșeu real.

### Refolosirea resturilor
Butonul „Pune resturile în stoc” actualizează stocul ca după tăiere: plăcile folosite se scad (cele cu număr limitat de bucăți), iar resturile se adaugă **la începutul** listei de plăci, cu cost 0 (materialul e deja plătit), ca să fie consumate primele la comanda următoare.

### Limitări
- Alegerea „cel mai mare rest întâi” e greedy, nu garantează împărțirea optimă a spațiului rămas.
- La planurile care nu sunt guillotine (MaxRects), scoaterea unui rest poate necesita o tăietură în plus.

---

## 6. Limita inferioară teoretică („mai bine de atât nu se poate”)

### Ideea
Oricum am așeza piesele, plăcile folosite trebuie să aibă **împreună cel puțin aria tuturor pieselor**. De aici rezultă două limite (cod în `cutting/bounds.py`):
- **numărul minim de plăci** — luăm plăcile din stoc de la cea mai mare la cea mai mică (așa acoperim aria cu cât mai puține plăci), până când aria lor ajunge la aria pieselor;
- **costul minim** — plătim exact aria pieselor, luând întâi materialul cel mai ieftin (cost/m²), ca și cum n-ar rămâne niciun rest.

Nicio soluție nu poate folosi mai puține plăci sau costa mai puțin. Dacă un algoritm atinge minimul, numărul lui de plăci e **sigur optim**; dacă e „+2”, știm că se pierd cel mult 2 plăci față de optim.

### Exemplu
Placă 100×100, 5 piese de 50×100 → aria pieselor = 25.000 mm² = 2,5 plăci → **minim 3 plăci**.

### Limitări
- Limita ignoră forma pieselor și kerf-ul, deci optimul real poate fi mai mare decât ea (de ex. 3 piese de 60×60 pe plăci de 100×100 au aria a 1,08 plăci → minim 2, dar în realitate trebuie 3).
- La stocul mixt, limita ia întâi plăcile cele mai mari, pe când aplicația folosește plăcile **în ordinea din listă** (resturile întâi). De aceea, în setul „Stoc mixt” algoritmii apar cu „+2”: folosesc intenționat resturile mici, care sunt gratuite.

---

## 6b. Costul tăierii și costul de producție

### Ideea
Costul nu înseamnă doar plăcile: fiecare metru tăiat costă (timp de mașină, uzura pânzei). Aplicația estimează **lungimea de tăiere** a fiecărei plăci (cod în `cutting/cuts.py`) și calculează:
- **cost tăiere** = metri de tăiere × preț relativ pe metru (setare în pagină, implicit 2). Costurile nu sunt în lei, ci în unități relative: contează doar raportul dintre prețul unui metru de tăiere și prețul unui m² de placă;
- **cost producție** = cost material (plăcile folosite) + cost tăiere.

„Cel mai bun” algoritm se alege după **costul de producție**, nu doar după costul materialului.

### Cum se estimează lungimea de tăiere
1. Fiecare latură a unei piese trebuie tăiată, **cu excepția** laturilor care stau pe marginea plăcii (acolo placa e deja tăiată).
2. Dacă două piese stau lipite (la distanța unui kerf sau mai puțin), **o singură tăietură le desparte pe amândouă**, deci porțiunea lor comună se numără o singură dată.

### Exemplu
Placă 1000×1000, 4 piese de 500×500 care o umplu: laturile interioare au în total 4 × 1000 mm, dar fiecare tăietură e comună pentru două piese → **2 m** (o tăietură verticală + una orizontală).

### Limitări
- E o estimare: la un fierăstrău de panouri tăietura merge de la o margine la alta, uneori și prin zona de deșeu, deci lungimea reală poate fi puțin mai mare. Estimarea se face la fel pentru toți algoritmii, deci comparația rămâne corectă.
- Nu se numără tăieturile pentru separarea resturilor reutilizabile.
- Minimul teoretic de cost (secțiunea 6) se referă doar la material.

---

## 7. Benchmark (pagina „Benchmark”)

Rulează toți algoritmii pe **6 seturi de date** generate aleator, dar cu **seed fix**, deci reproductibile: puține piese mari, multe piese mici, mix realist, stoc mixt, o comandă mare și multe piese mari. Fiecare soluție trece prin validare.

Pentru fiecare set se afișează: utilizarea, plăcile față de minimul teoretic, restul reutilizabil, deșeul real, metrii de tăiere, costul de producție și timpul, plus graficul „Unde merge materialul”. Rezumatul arată, pentru fiecare algoritm, câte seturi a câștigat, în câte a atins numărul optim de plăci și utilizarea medie. Câmpul „Variantă date” schimbă seed-urile, ca să verifici că concluziile se păstrează și pe alte date.

Concluzii pe seturile standard (seed 0):
- Pe seturile mici toți algoritmii folosesc același număr de plăci; diferența apare doar la restul reutilizabil și la deșeul real.
- Pe seturile mari, NFDH folosește clar mai multe plăci (ex: 17 față de 13 la „Multe piese mari”), iar FFDH, Guillotine și MaxRects ating minimul teoretic la „Comandă mare”.
- MaxRects e cel mai lent, dar rămâne sub câțiva milisecunde.

---

## Comparație generală

| Criteriu | NFDH | FFDH | Guillotine | MaxRects |
|----------|------|------|------------|----------|
| Complexitate | O(n log n) | O(n² · s) | O(n · r) | O(n · r²) |
| Utilizare tipică | 60-75% | 70-80% | 75-85% | 80-95% |
| Tăieturi guillotine | ✅ Da (în 2 etape: rafturi, apoi piese) | ✅ Da (în 2 etape) | ✅ Da | ❌ Nu neapărat |
| Simplitate | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐ | ⭐ |
| Recomandare | Prototipare | Producție simplă | Producție reală | Producție optimizată |

Unde:
- **n** = numărul de piese
- **s** = numărul de rafturi (shelves)
- **r** = numărul de dreptunghiuri libere

---

## Bibliografie

- Lodi, A., Martello, S., Vigo, D. (2002). *Two-dimensional packing problems: A survey*. European Journal of Operational Research.
- Jylänki, J. (2010). *A Thousand Ways to Pack the Bin — A Practical Approach to Two-Dimensional Rectangle Bin Packing*. Survey paper.
- Coffman, E.G., Garey, M.R., Johnson, D.S. (1980). *An Application of Bin-Packing to Multiprocessor Scheduling*. SIAM Journal on Computing.
