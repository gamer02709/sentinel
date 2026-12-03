// Plan sau grafic mărit la clic, pe tot ecranul (util la proiector).
// Imaginile cu clasa „zoomable" se deschid într-un <dialog>; Esc, clic sau ✕ îl închid.
// Folosește un singur „ascultător" pe pagină, deci merge și pentru planurile sosite în flux.

(function () {
  const dialog = document.getElementById("zoom-dialog");
  const image = dialog.querySelector("img");

  document.addEventListener("click", (event) => {
    const target = event.target.closest("img.zoomable");
    if (!target) return;
    image.src = target.src;
    image.alt = target.alt;
    dialog.querySelector(".zoom-caption").textContent = target.alt;
    dialog.showModal();
  });

  // Orice clic în fereastra mărită o închide (Esc o închide singur)
  dialog.addEventListener("click", () => dialog.close());
})();
