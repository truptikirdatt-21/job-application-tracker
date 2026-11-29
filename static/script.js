const form = document.querySelector("#form");
const list = document.querySelector("#list");
const message = document.querySelector("#message");
const search = document.querySelector("#search");
const filter = document.querySelector("#filter");
let editingId = null;

// Send a request to the Flask API and return the JSON reply.
async function api(url, method = "GET", body) {
  const response = await fetch(url, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (response.status === 204) return null;
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed.");
  return data;
}

// textContent (not innerHTML) stops user text from running as code.
function element(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}

function today() {
  const now = new Date();
  now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
  return now.toISOString().slice(0, 10);
}

function resetForm() {
  editingId = null;
  form.reset();
  form.elements.applied_on.value = today();
  document.querySelector("#form-title").textContent = "Add application";
  document.querySelector("#save").textContent = "Add";
  document.querySelector("#cancel").hidden = true;
}

function startEdit(item) {
  editingId = item.id;
  for (const key of ["company", "role", "status", "applied_on", "notes"]) {
    form.elements[key].value = item[key];
  }
  document.querySelector("#form-title").textContent = "Edit application";
  document.querySelector("#save").textContent = "Save changes";
  document.querySelector("#cancel").hidden = false;
  form.scrollIntoView({ behavior: "smooth" });
}

async function remove(item) {
  if (!confirm(`Delete the application to ${item.company}?`)) return;
  try {
    await api(`/api/applications/${item.id}`, "DELETE");
    if (editingId === item.id) resetForm();
    await refresh();
  } catch (err) {
    message.textContent = err.message;
  }
}

function renderItem(item) {
  const row = document.createElement("li");
  const info = document.createElement("div");
  info.append(
    element("strong", `${item.company} - ${item.role}`),
    element("span", item.status, `badge ${item.status}`),
    element("p", `Applied on ${item.applied_on}`),
  );
  if (item.notes) info.append(element("p", item.notes));

  const buttons = element("div", "", "buttons");
  const edit = element("button", "Edit", "secondary");
  const del = element("button", "Delete", "danger");
  edit.addEventListener("click", () => startEdit(item));
  del.addEventListener("click", () => remove(item));
  buttons.append(edit, del);

  row.append(info, buttons);
  return row;
}

async function refresh() {
  const query = new URLSearchParams({ q: search.value, status: filter.value });
  const [items, stats] = await Promise.all([
    api(`/api/applications?${query}`),
    api("/api/stats"),
  ]);

  list.replaceChildren(...items.map(renderItem));
  if (!items.length) list.append(element("li", "No applications found."));

  const cards = [["Total", stats.total], ...Object.entries(stats.by_status)];
  document.querySelector("#stats").replaceChildren(
    ...cards.map(([label, count]) => {
      const card = element("div", "", "stat");
      card.append(element("strong", count), element("span", label));
      return card;
    }),
  );
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  message.textContent = "";
  const data = Object.fromEntries(new FormData(form));
  const save = document.querySelector("#save");
  save.disabled = true;
  try {
    if (editingId === null) await api("/api/applications", "POST", data);
    else await api(`/api/applications/${editingId}`, "PUT", data);
    resetForm();
    await refresh();
  } catch (err) {
    message.textContent = err.message;
  } finally {
    save.disabled = false;
  }
});

document.querySelector("#cancel").addEventListener("click", resetForm);
search.addEventListener("input", () => refresh().catch((e) => (message.textContent = e.message)));
filter.addEventListener("change", () => refresh().catch((e) => (message.textContent = e.message)));

resetForm();
refresh().catch((e) => (message.textContent = e.message));
