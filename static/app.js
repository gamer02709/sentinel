// Puțin JavaScript doar pentru comoditate în pagină:
// adăugare / ștergere rânduri, lipire din Excel, un mic rezumat,
// deschiderea unui proiect, butonul de imprimare și starea „Se calculează...".
// Toate calculele de tăiere se fac pe server, în Python.

const tables = {
  stock: document.getElementById("stock-body"),
  piece: document.getElementById("piece-body"),
};

// Generează următorul ID liber pentru piese: P1, P2, P3, ...
function nextPieceId() {
  const used = new Set(
    [...tables.piece.querySelectorAll('input[name="piece_id"]')].map((input) => input.value.trim())
  );
  let i = 1;
  while (used.has("P" + i)) i++;
  return "P" + i;
}

// Afișează mesajul „tabel gol" doar când tabelul nu are rânduri.
function updateEmptyHints() {
  for (const [name, body] of Object.entries(tables)) {
    document.querySelector(`[data-empty-for="${name}"]`).hidden = body.rows.length > 0;
  }
  updateSummary();
}

// Rezumat: câte piese și ce suprafață trebuie decupată.
function updateSummary() {
  let count = 0;
  let area = 0;
  for (const row of tables.piece.rows) {
    const w = parseFloat(row.querySelector('[name="piece_width"]').value) || 0;
    const h = parseFloat(row.querySelector('[name="piece_height"]').value) || 0;
    const q = parseInt(row.querySelector('[name="piece_quantity"]').value) || 0;
    count += q;
    area += (w * h * q) / 1e6;
  }
  document.getElementById("summary").innerHTML =
    `<span><strong>${count}</strong> piese</span><span><strong>${area.toFixed(2)}</strong> m² de decupat</span>`;
}

// Butoanele „+ Adaugă": copiază rândul din <template>.
document.querySelectorAll("[data-add-row]").forEach((button) => {
  button.addEventListener("click", () => {
    const row = newRow(button.dataset.addRow);
    row.querySelector("input:not([name$='_id'])").focus();
    updateEmptyHints();
  });
});

// Un rând nou, copiat din <template> (pentru piese primește și un ID liber).
function newRow(name) {
  const row = document.getElementById(`${name}-template`).content.firstElementChild.cloneNode(true);
  if (name === "piece") row.querySelector('[name="piece_id"]').value = nextPieceId();
  tables[name].appendChild(row);
  return row;
}

// Valoarea unei celule din Excel pentru un <select> Da/Nu (rotire).
function yesNo(text) {
  return ["0", "nu", "no", "false", "fals"].includes(text.toLowerCase()) ? "0" : "1";
}

// Lipire din Excel: Excel copiază celulele ca text, cu Tab între coloane și
// rând nou între rânduri. Le punem în tabel începând cu celula în care s-a lipit;
// dacă nu mai sunt rânduri, le adăugăm. Un rând de antet (text în loc de număr) e sărit.
function pasteCells(event, name) {
  const text = event.clipboardData.getData("text/plain");
  if (!text.includes("\t") && !text.trim().includes("\n")) return;  // o singură valoare: lipire normală
  event.preventDefault();

  const lines = text.replace(/\r/g, "").split("\n").filter((line) => line.trim() !== "");
  const body = tables[name];
  let rowIndex = event.target.closest("tr").rowIndex - 1;   // -1: rândul de antet
  const colIndex = event.target.closest("td").cellIndex;

  lines.forEach((line, i) => {
    const cells = line.split("\t").map((c) => c.trim());
    const sample = document.getElementById(`${name}-template`).content.firstElementChild;
    const isHeader = cells.some((c, j) => {
      const field = sample.cells[colIndex + j]?.querySelector("input");
      return field?.type === "number" && c !== "" && isNaN(Number(c.replace(",", ".")));
    });
    if (i === 0 && isHeader) return;

    const row = body.rows[rowIndex] || newRow(name);
    rowIndex++;
    cells.forEach((value, j) => {
      const field = row.cells[colIndex + j]?.querySelector("input, select");
      if (!field) return;
      if (field.tagName === "SELECT") field.value = yesNo(value);
      else if (field.type === "number") field.value = value.replace(/\s/g, "").replace(",", ".");
      else field.value = value;
    });
  });
  updateEmptyHints();
}

// Butonul „Șterge tot" (piese).
document.querySelectorAll("[data-clear]").forEach((button) => {
  button.addEventListener("click", () => {
    tables[button.dataset.clear].innerHTML = "";
    updateEmptyHints();
  });
});

// Butoanele ✕ (un singur „ascultător" pe tabel, merge și pentru rândurile noi).
Object.entries(tables).forEach(([name, body]) => {
  body.addEventListener("paste", (event) => pasteCells(event, name));
  body.addEventListener("click", (event) => {
    if (event.target.classList.contains("remove-row")) {
      event.target.closest("tr").remove();
      updateEmptyHints();
    }
  });
  body.addEventListener("input", updateSummary);
});

// Câmpurile marcate greșit de server: când utilizatorul le modifică, scoatem marcajul.
document.getElementById("main-form").addEventListener("input", (event) => {
  const field = event.target;
  if (field.getAttribute("aria-invalid") === "true") {
    field.removeAttribute("aria-invalid");
    document.getElementById(field.getAttribute("aria-describedby"))?.remove();
    field.removeAttribute("aria-describedby");
  }
});

// Cât timp serverul calculează, arătăm pe buton că se lucrează.
document.getElementById("main-form").addEventListener("submit", (event) => {
  const button = event.submitter;
  // „Salvează" descarcă un fișier și pagina rămâne, deci nu arătăm „Se calculează…"
  if (button && !["upload", "save_project", "load_project"].includes(button.value)) {
    button.classList.add("loading");
    button.dataset.label = button.textContent;
    button.textContent = "Se calculează…";
  }
});

// Dacă pagina e readusă din istoric (butonul Înapoi), refacem textul butoanelor.
window.addEventListener("pageshow", () => {
  document.querySelectorAll("button.loading").forEach((b) => {
    b.classList.remove("loading");
    b.textContent = b.dataset.label;
  });
});

// „Deschide proiect": după alegerea fișierului, trimitem formularul direct.
document.querySelectorAll("[data-auto-submit]").forEach((input) => {
  input.addEventListener("change", () => {
    if (input.files.length) {
      const form = document.getElementById("main-form");
      form.requestSubmit(document.getElementById("load-project-btn"));
    }
  });
});

// „Printează fișa": fișa de tăiere arată bine pe hârtie datorită regulilor @media print din CSS.
document.querySelectorAll("[data-print]").forEach((button) => {
  button.addEventListener("click", () => window.print());
});

// „⤓ PNG" de sub fiecare plan: descarcă exact imaginea afișată (data:image/png din <img>).
// (un singur „ascultător" pe pagină: planurile sosesc în flux, după ce scriptul a rulat)
document.addEventListener("click", (event) => {
  const link = event.target.closest("[data-png-from]");
  if (link) link.href = document.getElementById(link.dataset.pngFrom).src;
});

updateEmptyHints();

// Dacă serverul a găsit câmpuri greșite, ducem cursorul în primul dintre ele.
const firstInvalid = document.querySelector('[aria-invalid="true"]');
if (firstInvalid) {
  firstInvalid.scrollIntoView({ block: "center" });
  firstInvalid.focus({ preventScroll: true });
}

// După Optimizează / Compară, derulăm la rezultate imediat ce încep să sosească.
// Pagina vine în flux și scriptul rulează ÎNAINTE de rezultate, așa că
// urmărim pagina până apare secțiunea #rezultate (sau până se termină de încărcat).
const resultsWatcher = new MutationObserver(() => {
  const results = document.getElementById("rezultate");
  if (results) {
    resultsWatcher.disconnect();
    results.scrollIntoView({ behavior: "smooth", block: "start" });
  }
});
resultsWatcher.observe(document.body, { childList: true, subtree: true });
document.addEventListener("DOMContentLoaded", () => resultsWatcher.disconnect());
