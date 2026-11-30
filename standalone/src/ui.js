// Adapted from static/js, using local functions instead of server calls. Edit by hand if static/js changes.
(() => {
let timer, latest = 0;
const input = $("#password");

const payload = () => ({
  password: input.value,
  personal: [...document.querySelectorAll(".personal")].map((x) => x.value).filter(Boolean),
});

const list = (id, items) => $(id).replaceChildren(...items.map((t) => el("li", "", t)));

const checklist = (id, rules) => $(id).replaceChildren(...rules.map((r) => {
  const li = el("li", "list-group-item d-flex justify-content-between py-1 px-0");
  li.append(el("span", "", r.rule),
    el("span", `badge text-bg-${r.passed ? "success" : "danger"} align-self-center`, r.passed ? "Pass" : "Fail"));
  return li;
}));

function reset() {
  $("#meter").value = 0;
  $("#rating").className = "badge text-bg-secondary fs-6";
  $("#rating").textContent = "Waiting for input";
  $("#score").textContent = "";
  $("#details").classList.add("d-none");
  $("#error").classList.add("d-none");
  $("#complexity").replaceChildren(el("li", "list-group-item text-muted", "Results appear as you type."));
  $("#nist").replaceChildren();
  document.querySelectorAll(".report").forEach((b) => (b.disabled = true));
}

function render(r) {
  $("#error").classList.add("d-none");
  $("#meter").value = Math.max(r.score, 3);
  $("#meter").dataset.level = r.color;
  $("#rating").className = `badge text-bg-${r.color} fs-6`;
  $("#rating").textContent = r.rating;
  $("#score").textContent = `${r.score} / 100`;
  $("#sLength").textContent = r.length;
  $("#sTypes").textContent = `${r.character_types} / 4`;
  $("#sBits").textContent = r.entropy_bits;
  list("#warnings", r.warnings.length ? r.warnings : ["No obvious weaknesses detected."]);
  list("#tips", r.recommendations);
  checklist("#complexity", r.complexity);
  checklist("#nist", r.nist);
  $("#times").replaceChildren(...r.crack_times.map((c) => {
    const tr = el("tr");
    tr.append(el("td", "", c.scenario), el("td", "fw-semibold text-end", c.time));
    return tr;
  }));
  $("#details").classList.remove("d-none");
  document.querySelectorAll(".report").forEach((b) => (b.disabled = false));
}

function showError(message) {
  $("#error").textContent = message;
  $("#error").classList.remove("d-none");
}

function schedule() {
  clearTimeout(timer);
  const id = ++latest;             // ignore replies that arrive out of order
  if (!input.value) return reset();
  timer = setTimeout(async () => {
    try {
      const p = payload();
      const data = analyze(p.password, p.personal);
      if (id === latest) render(data);
    } catch (e) { if (id === latest) showError(e.message); }
  }, 250);
}

function loadSuggestions() {
  try {
    const items = suggestions();
    $("#suggestions").replaceChildren(...items.map(passwordRow));
  } catch (e) { showError(e.message); }
}

input.addEventListener("input", schedule);
document.querySelectorAll(".personal").forEach((x) => x.addEventListener("input", schedule));
$("#toggle").addEventListener("click", () => {
  const hidden = input.type === "password";
  input.type = hidden ? "text" : "password";
  $("#toggle").textContent = hidden ? "Hide" : "Show";
});
$("#refresh").addEventListener("click", loadSuggestions);
const printArea = $("#printReport");
const currentReport = () => { const p = payload(); return reportText(analyze(p.password, p.personal)); };
document.querySelectorAll(".report").forEach((button) => button.addEventListener("click", () => {
  try {
    const text = currentReport();
    if (button.dataset.format === "pdf") {
      printArea.textContent = text;
      window.print();
      return;
    }
    const link = el("a");
    link.href = URL.createObjectURL(new Blob([text], { type: "text/plain" }));
    link.download = "password_report.txt";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    toast("Report downloaded");
  } catch (e) { showError(e.message); }
}));
// Printing from the browser menu also gives the report, never the password screen
window.addEventListener("beforeprint", () => {
  try { printArea.textContent = currentReport(); }
  catch { printArea.textContent = "Enter a password in the Analyzer to create a report."; }
});
loadSuggestions();
})();
(() => {
function generate(event) {
  if (event) event.preventDefault();
  const settings = { mode: $("#mode").value, length: +$("#length").value,
    words: +$("#words").value, separator: $("#separator").value };
  ["lower", "upper", "digits", "symbols", "avoid_ambiguous", "capitalize", "number"]
    .forEach((id) => (settings[id] = $(`#${id}`).checked));
  try {
    const make = settings.mode === "passphrase" ? passphrase : randomPassword;
    const items = Array.from({ length: 5 }, () => make(settings));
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
})();

function showPage() {
  const wanted = location.hash.slice(1);
  const name = document.getElementById(`page-${wanted}`) ? wanted : "analyzer";
  document.querySelectorAll(".page").forEach((s) => s.classList.toggle("d-none", s.id !== `page-${name}`));
  document.querySelectorAll("[data-page]").forEach((a) => {
    a.classList.toggle("active", a.dataset.page === name);
    a.classList.toggle("fw-semibold", a.dataset.page === name);
  });
  bootstrap.Collapse.getInstance($("#menu"))?.hide();
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", showPage);
showPage();
