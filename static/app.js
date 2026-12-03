// Puțin JavaScript doar pentru tabelul de piese (adaugă / șterge rânduri).
// Toate calculele se fac pe server, în Python.

const body = document.getElementById("pieces-body");
const template = document.getElementById("row-template");
const emptyHint = document.getElementById("empty-hint");

// Generează următorul ID liber: P1, P2, P3, ...
function nextPieceId() {
  const used = new Set(
    [...body.querySelectorAll('input[name="piece_id"]')].map((input) => input.value.trim())
  );
  let i = 1;
  while (used.has("P" + i)) i++;
  return "P" + i;
}

function updateEmptyHint() {
  emptyHint.hidden = body.rows.length > 0;
}

document.getElementById("add-row").addEventListener("click", () => {
  const row = template.content.firstElementChild.cloneNode(true);
  row.querySelector('input[name="piece_id"]').value = nextPieceId();
  body.appendChild(row);
  row.querySelector('input[name="piece_label"]').focus();
  updateEmptyHint();
});

document.getElementById("clear-rows").addEventListener("click", () => {
  body.innerHTML = "";
  updateEmptyHint();
});

// Un singur "ascultător" pentru toate butoanele ✕ (și pentru rândurile adăugate ulterior).
body.addEventListener("click", (event) => {
  if (event.target.classList.contains("remove-row")) {
    event.target.closest("tr").remove();
    updateEmptyHint();
  }
});

// După Optimizează / Compară, derulăm pagina direct la rezultate.
const results = document.getElementById("rezultate");
if (results) results.scrollIntoView({ behavior: "smooth" });
