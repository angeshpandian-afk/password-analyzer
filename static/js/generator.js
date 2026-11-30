async function generate(event) {
  if (event) event.preventDefault();
  const settings = { mode: $("#mode").value, length: +$("#length").value,
    words: +$("#words").value, separator: $("#separator").value };
  ["lower", "upper", "digits", "symbols", "avoid_ambiguous", "capitalize", "number"]
    .forEach((id) => (settings[id] = $(`#${id}`).checked));
  try {
    const items = await (await api("/api/generate", settings)).json();
    $("#results").replaceChildren(...items.map(passwordRow));
    $("#genError").classList.add("d-none");
  } catch (e) {
    $("#results").replaceChildren();
    $("#genError").textContent = e.message;
    $("#genError").classList.remove("d-none");
  }
}
$("#genForm").addEventListener("submit", generate);
$("#mode").addEventListener("change", () => {
  const phrase = $("#mode").value === "passphrase";
  $("#phraseOpts").classList.toggle("d-none", !phrase);
  $("#randomOpts").classList.toggle("d-none", phrase);
  generate();
});
["length", "words"].forEach((id) =>
  $(`#${id}`).addEventListener("input", () => ($(`#${id}Val`).textContent = $(`#${id}`).value)));
generate();
