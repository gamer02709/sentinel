// Puțin JavaScript doar pentru comoditate în pagină:
// adăugare / ștergere rânduri, un mic rezumat și starea „Se calculează...".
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
    const name = button.dataset.addRow;
    const row = document.getElementById(`${name}-template`).content.firstElementChild.cloneNode(true);
    if (name === "piece") row.querySelector('[name="piece_id"]').value = nextPieceId();
    tables[name].appendChild(row);
    row.querySelector("input:not([name$='_id'])").focus();
    updateEmptyHints();
  });
});

// Butonul „Șterge tot" (piese).
document.querySelectorAll("[data-clear]").forEach((button) => {
  button.addEventListener("click", () => {
    tables[button.dataset.clear].innerHTML = "";
    updateEmptyHints();
  });
});

// Butoanele ✕ (un singur „ascultător" pe tabel, merge și pentru rândurile noi).
Object.values(tables).forEach((body) => {
  body.addEventListener("click", (event) => {
    if (event.target.classList.contains("remove-row")) {
      event.target.closest("tr").remove();
      updateEmptyHints();
    }
  });
  body.addEventListener("input", updateSummary);
});

// Cât timp serverul calculează, arătăm pe buton că se lucrează.
document.getElementById("main-form").addEventListener("submit", (event) => {
  const button = event.submitter;
  if (button && button.value !== "upload") {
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

updateEmptyHints();

// După Optimizează / Compară, derulăm pagina direct la rezultate.
const results = document.getElementById("rezultate");
if (results) results.scrollIntoView({ behavior: "smooth", block: "start" });
