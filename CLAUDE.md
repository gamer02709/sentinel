\---

name: debitare-placi

description: Folosește când construiești sau modifici aplicația de optimizare a tăierii plăcilor (MDF/PAL) prin 2D bin packing: algoritmi, indicatori, vizualizare matplotlib, interfață web FastAPI + HTML/CSS, comparație și teste.

\---



\# Aplicație de optimizare a tăierii plăcilor (tot în Python)



\## Rolul tău

Construiești TOT proiectul: algoritmi, indicatori, vizualizare și interfață. Utilizatorul este student și va prezenta proiectul, deci codul trebuie să fie simplu, clar și explicabil, nu "inteligent".



\## Stack (nu adăuga altceva fără să întrebi)

\- Python 3.10+, mediu virtual `.venv`, dependențe în `requirements.txt`

\- `matplotlib` pentru TOATE graficele (planuri de tăiere și comparații)

\- `fastapi` + `uvicorn` pentru interfață web; pagina HTML generată cu `jinja2` (`templates/`), stil în `static/style.css`, JS minim în `static/app.js` (doar comodități: adăugare/ștergere rânduri cu „Anulează”, ordinea plăcilor ↑↓, sortare și căutare în tabelul de piese, lipire din Excel, deschidere proiect, buton de imprimare, contor la încărcare, animația pas cu pas = doar ascunde/arată piese), `static/theme.js` (tema luminoasă/întunecată) și `static/zoom.js` (plan mărit la clic, `<dialog>`); calculele rămân în Python

\- Figurile matplotlib se trimit în pagină ca PNG base64 (`<img src="data:image/png;base64,...">`)

\- `pandas` pentru tabele și import/export CSV

\- `pytest` pentru teste

\- Fără Vite, React sau framework JS/CSS; fără altă bibliotecă grafică. `rectpack` doar opțional, ca referință de comparație.



\## Structură

&#x20;   app.py                  # interfața FastAPI (rute + citire formular, fără logică de algoritm)

&#x20;   examples.py             # exemple de comenzi pentru butoanele „Încarcă exemplu”

&#x20;   render.yaml             # găzduire pe Render (gratuit): build + comanda de pornire uvicorn

&#x20;   templates/base.html     # antet + meniu, comun paginilor

&#x20;   templates/\_icons.html  # iconițele SVG (sprite cu <symbol> + macro icon("nume")), fără bibliotecă

&#x20;   templates/index.html    # pagina de optimizare (Jinja2)

&#x20;   templates/benchmark.html # pagina de benchmark (GET /benchmark)

&#x20;   static/style.css, app.js, theme.js, zoom.js

&#x20;   cutting/

&#x20;     models.py             # dataclass-uri: Board, Piece, Placement, Solution

&#x20;     algorithms/

&#x20;       base.py             # pașii comuni + BoardStock: solve(boards, pieces, kerf) -> Solution

&#x20;       shelf.py            # rafturi, folosite de NFDH și FFDH

&#x20;       nfdh.py             # Next Fit Decreasing Height (baza)

&#x20;       ffdh.py             # First Fit Decreasing Height

&#x20;       guillotine.py       # Guillotine (Best Short Side Fit + split rule)

&#x20;       maxrects.py         # MaxRects (Best Short Side Fit)

&#x20;     metrics.py            # utilizare %, deșeu m², nr. plăci, cost, timp

&#x20;     geometry.py           # dreptunghiuri libere (comun pentru MaxRects și resturi)

&#x20;     offcuts.py            # resturi reutilizabile (ambele laturi >= latura minimă) vs deșeu real

&#x20;     bounds.py             # limita inferioară teoretică: nr. minim de plăci, cost minim

&#x20;     cuts.py               # lungimea de tăiere (tăieturi comune numărate o dată) și costul tăierii

&#x20;     steps.py              # pașii unui algoritm (ordinea după sortare + unde ajunge fiecare piesă), pentru animație

&#x20;     plotting.py           # funcții matplotlib (returnează Figure)

&#x20;     validation.py         # verificări de corectitudine a unei soluții

&#x20;     benchmark.py          # rulează toți algoritmii pe aceleași date

&#x20;   tests/

&#x20;   docs/ALGORITHMS.md      # explicație simplă a fiecărui algoritm

&#x20;   README.md

\- Logica din `cutting/` NU importă fastapi. Trebuie să poată fi rulată și din terminal și testată separat.



\## Convenții de date

\- Unitate: milimetri. Origine: stânga-sus a plăcii, x spre dreapta, y în jos.

\- Piesă: id, width, height, quantity, can\_rotate. Placă: width, height, quantity (0 = nelimitat), cost\_per\_m2, label.

\- Stocul poate avea mai multe tipuri de plăci; se folosesc în ordinea listei (primul tip care mai are bucăți și pe care încape piesa). `Solution.sheets[i]` = tipul plăcii cu `board\_index == i`. Nu se deschid plăci goale.

\- Kerf (lățimea tăieturii, mm) se ia în calcul la amplasare.

\- Placement: piece\_id, board\_index, x, y, width, height (după rotire), rotated.

\- Piesele care nu încap pe nicio placă merg în `unplaced`, nu se ignoră și nu se pierd.



\## Algoritmi

\- Toți implementează aceeași interfață și primesc aceleași date, ca să fie comparabili.

\- Implementarea o scrii tu (cod propriu), nu din bibliotecă. Comentează fiecare pas important.

\- Algoritmii sunt deterministici; dacă adaugi unul aleator (genetic, simulated annealing), primește `seed`.

\- Sortarea pieselor (de obicei descrescător după înălțime sau arie) e parte din algoritm, documentat.

\- Tratează rotirea (dacă `can\_rotate`) și cazul în care o piesă nu încape.



\## Vizualizare (matplotlib)

\- Backend non-interactiv (`matplotlib.use("Agg")`) când rulează sub server web sau teste.

\- O placă = o figură/ax: `Rectangle` pentru placă (contur gros) și câte un `Rectangle` pentru fiecare piesă.

\- `ax.set\_aspect("equal")`, `ax.invert\_yaxis()` (originea sus-stânga), limite = dimensiunile plăcii.

\- Culoare stabilă per `piece\_id` (aceeași piesă are mereu aceeași culoare); id și dimensiuni scrise în centrul piesei dacă încap, altfel omise.

\- Piesele rotite au un marcaj vizibil (hașură sau chenar diferit). Zona rămasă rămâne goală/gri deschis.

\- Titlu per placă cu utilizarea ei (%). Etichete și titluri în română.

\- Comparația: bar chart cu utilizare (%) per algoritm, unul cu împărțirea materialului (piese / rest reutilizabil / deșeu real), unul cu costul de producție (material + tăiere), unul cu nr. de plăci și unul cu timp de execuție.

\- Funcțiile din `plotting.py` returnează `Figure`; nu apelează `plt.show()`.



\## Interfață (FastAPI + HTML/CSS)

\- Un singur formular HTML (POST /); butonul apăsat trimite câmpul `action` (optimize, optimize:<algoritm>, compare, upload, add\_offcuts, example:<cheie>, save\_project, load\_project, animate, animate:<algoritm>).

\- Tabele editabile pentru stocul de plăci și pentru piese (rânduri adăugate/șterse din JS); încărcare piese din CSV.

\- Câmpuri pentru kerf, latura minimă a unui rest, preț relativ tăiere/m (costurile sunt unități relative, nu lei), algoritm și buton "Optimizează".

\- Cost producție = cost material + metri de tăiere × preț/m; „cel mai bun” algoritm se alege după el.

\- Buton/secțiune "Compară algoritmii": tabel + grafice de comparație + planurile tuturor algoritmilor unul lângă altul.

\- Sub fiecare plan: lista de tăiere a plăcii (piese grupate: id, denumire, dimensiuni cerute, bucăți, rotită). Fișa de tăiere se printează din CSS (`@media print`): o placă pe pagină A4, fără meniuri și butoane.

\- Etichete pentru piese (`piece\_labels`): una pe bucată, ordonate placă → sus-jos → stânga-dreapta; butonul „Etichete” tipărește doar etichetele (`body[data-print="labels"]`, coală A4 3 × 8 de 70 × 37 mm, `@page labels`).

\- Pe telefon (≤ 640 px) rândurile tabelelor editabile devin carduri (`td[data-label]`). Butoanele din rezultate sosesc după `app.js`, deci clicurile lor se ascultă pe `document`.

\- Proiect = setări + rândurile tabelelor, salvat/deschis ca JSON (`format: cutoptim2d-project`); JSON-ul de rezultat conține proiectul sub cheia `project`, deci poate fi și el redeschis.

\- Tema întunecată schimbă doar variabilele CSS (`:root[data-theme="dark"]`, doar pe ecran); imaginile matplotlib rămân pe fond deschis, ca pe hârtie.

\- Rezultat: figura fiecărei plăci, indicatori pe placă și total, avertisment pentru piesele neamplasate.

\- Material rămas = rest reutilizabil + deșeu real; resturile se desenează pe plan (verde, punctat) și pot fi puse în stoc (se scad plăcile folosite, resturile se adaugă la începutul listei, cost 0).

\- Validare input cu mesaje clare (valori > 0, câmpuri completate), fără excepții necontrolate în UI. Validarea o face serverul (formular `novalidate`): fiecare câmp greșit primește `aria-invalid="true"` (chenar roșu) și mesajul sub el (`field\_errors`, cheie `piece-<rând>-<câmp>` / `stock-<rând>-<câmp>` / numele setării).

\- Limite pentru comenzi mari (în `app.py`): `MAX\_TOTAL\_PIECES` bucăți în total, `MAX\_COMPARE\_PLANS` planuri mici pe algoritm în comparație, `MAX\_FORM\_FIELDS` câmpuri în formular. Figurile se desenează și se închid pe rând (`iter\_board\_figures`), nu toate odată.

\- Pagina de optimizare se trimite în flux (`StreamingResponse` + `template.stream()`): indicatorii apar imediat, planurile și graficele sunt generatoare desenate abia când șablonul ajunge la ele. Desenul trece prin `draw\_pngs` (sub `PLOT\_LOCK`, pyplot nu e sigur pe mai multe fire). `app.js` se încarcă înainte de rezultate; indicatorul „Se desenează…” dispare din CSS (`body:has(.stream-done)`).

\- Aspect: paleta #2A324B (bleumarin, culoarea principală) · #F7C59F (piersică, evidențiere: cel mai bun, pasul curent) · #767B91 · #C7CCDB · #E1E5EE, ca variabile în `:root` din `style.css` (tema întunecată le redefinește). Fără emoji în interfață: iconițele vin din `templates/\_icons.html` (`{{ ui.icon("download") }}`). Culorile graficelor matplotlib sunt în `cutting/plotting.py` (`\_ALGO\_COLORS` verificată pentru daltonism).

\- „Pas cu pas”: fiecare placă e desenată o dată cu `plot\_board(..., gids=...)` și trimisă ca SVG; piesa pasului n are id-ul `step-<n>` (eticheta `step-<n>-label`); `app.js` doar ascunde piesele cu pas > pasul curent. Descrierea pașilor o face serverul (JSON în pagină). Limită: `MAX\_ANIMATION\_STEPS`.

\- Export rezultat în CSV/JSON și PNG pentru fiecare placă, ca linkuri `data:` în pagină (conțin exact rezultatul afișat, nu se recalculează).



\## Corectitudine și teste

\- `validation.py` verifică orice soluție: nicio piesă nu iese din placă, nicio suprapunere, toate piesele apar fie plasate, fie în `unplaced`, cantitățile corespund.

\- Fiecare algoritm are teste pytest cu cazuri mici verificabile manual, plus caz în care piesele nu încap.

\- Rulează `validation` și în benchmark, pe fiecare soluție generată.

\- Benchmark: seturi de date reproductibile (seed fix), de mărimi diferite (puține / multe piese, piese mici / mari), cu rezultate puse într-un tabel și grafic, afișate în pagina `/benchmark` (cu „variantă date” = offset la seed).

\- Niciun algoritm nu are voie să folosească mai puține plăci decât limita inferioară (test în `test\_bounds.py`). Regula „cel mai bun algoritm” e în `benchmark.py` (`rank\_key`).



\## Mod de lucru

\- Începe cu un plan scurt (fișiere, ordine), apoi implementează pe pași: modele -> metrici -> un algoritm + teste -> vizualizare -> UI -> restul algoritmilor -> benchmark.

\- După fiecare pas rulează testele și spune ce ai rulat și rezultatul.

\- Fă commit Git după fiecare pas funcțional. Cere confirmare înainte să instalezi pachete în afara `requirements.txt`.

\- Scrie `docs/ALGORITHMS.md`: pentru fiecare algoritm, ideea în câteva propoziții, pașii, un exemplu mic și avantaje/dezavantaje. Studentul îl va folosi la prezentare.

\- Codul: funcții mici, nume clare, fără duplicare, docstring scurt pe fiecare funcție publică.

\- `README.md` în engleză: ce face proiectul, cum se instalează (`pip install -r requirements.txt`) și cum se pornește (`uvicorn app:app --reload`).

