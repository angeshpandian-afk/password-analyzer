// Shared helpers. Text is always inserted with textContent to prevent script injection.
const $ = (sel) => document.querySelector(sel);

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

async function api(url, payload) {
  const options = payload
    ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }
    : {};
  const res = await fetch(url, options);
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.error || "Request failed.");
  }
  return res;
}

function toast(message) {
  $("#toastText").textContent = message;
  bootstrap.Toast.getOrCreateInstance($("#toast"), { delay: 2000 }).show();
}

function passwordRow(item) {
  const box = el("div", "border rounded p-2 mb-2");
  const top = el("div", "d-flex justify-content-between small text-muted");
  top.append(el("span", "", item.type || "Generated"), el("span", "", `${item.bits} bits`));
  const row = el("div", "d-flex gap-2 align-items-center");
  const copy = el("button", "btn btn-sm btn-outline-primary ms-auto", "Copy");
  copy.type = "button";
  copy.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(item.password); toast("Copied to clipboard"); }
    catch { toast("Copy blocked. Select the text and copy it."); }
  });
  row.append(el("span", "pw", item.password), copy);
  box.append(top, row);
  return box;
}
