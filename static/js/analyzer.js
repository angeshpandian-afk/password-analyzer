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
      const data = await (await api("/api/analyze", payload())).json();
      if (id === latest) render(data);
    } catch (e) { if (id === latest) showError(e.message); }
  }, 250);
}

async function loadSuggestions() {
  try {
    const items = await (await api("/api/suggest")).json();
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
document.querySelectorAll(".report").forEach((button) => button.addEventListener("click", async () => {
  try {
    const blob = await (await api(`/api/report/${button.dataset.format}`, payload())).blob();
    const link = el("a");
    link.href = URL.createObjectURL(blob);
    link.download = `password_report.${button.dataset.format}`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    toast("Report downloaded");
  } catch (e) { showError(e.message); }
}));
loadSuggestions();
