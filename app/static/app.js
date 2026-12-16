const $ = (id) => document.querySelector(`[data-testid="${id}"]`);
const state = { token: sessionStorage.getItem("token"), role: sessionStorage.getItem("role"),
                name: sessionStorage.getItem("name"), page: 1 };

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  const res = await fetch(path, { ...options, headers });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Request failed");
  return body;
}

function toast(message, isError = false) {
  const t = $("toast");
  t.textContent = message;
  t.className = isError ? "toast error" : "toast";
  t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => (t.hidden = true), 3000);
}

function renderAuth() {
  const loggedIn = Boolean(state.token);
  $("login-section").hidden = loggedIn;
  $("logout").hidden = !loggedIn;
  $("welcome").hidden = !loggedIn;
  $("nav-applications").hidden = !(loggedIn && state.role === "seeker");
  $("welcome").textContent = loggedIn ? `Hi, ${state.name}` : "";
}

function jobCard(job) {
  const li = document.createElement("li");
  li.dataset.testid = "job-card";
  li.dataset.jobId = job.id;
  li.innerHTML = `
    <h3 data-testid="job-title"></h3>
    <p><span data-testid="job-company"></span> · <span data-testid="job-location"></span>
       · ${job.min_exp}-${job.max_exp} yrs</p>
    <p class="skills" data-testid="job-skills"></p>`;
  li.querySelector('[data-testid="job-title"]').textContent = job.title;
  li.querySelector('[data-testid="job-company"]').textContent = job.company;
  li.querySelector('[data-testid="job-location"]').textContent = job.location;
  li.querySelector('[data-testid="job-skills"]').textContent = job.skills.join(", ");
  if (state.role === "seeker") {
    const btn = document.createElement("button");
    btn.dataset.testid = "apply-button";
    btn.textContent = "Apply";
    btn.onclick = async () => {
      try {
        await api(`/api/jobs/${job.id}/apply`, { method: "POST" });
        btn.textContent = "Applied";
        btn.disabled = true;
        toast(`Applied to ${job.title}`);
      } catch (e) { toast(e.message, true); }
    };
    li.appendChild(btn);
  }
  return li;
}

async function runSearch(page = 1) {
  const params = new URLSearchParams({ q: $("search-keyword").value, page, size: 5 });
  if ($("search-location").value) params.set("location", $("search-location").value);
  if ($("search-experience").value) params.set("experience", $("search-experience").value);
  try {
    const data = await api(`/api/jobs?${params}`);
    state.page = data.page;
    $("job-list").replaceChildren(...data.items.map(jobCard));
    $("result-count").textContent = data.total === 0 ? "No jobs found" : `${data.total} jobs found`;
    $("page-info").textContent = data.total_pages ? `Page ${data.page} of ${data.total_pages}` : "";
    $("prev-page").disabled = data.page <= 1;
    $("next-page").disabled = data.page >= data.total_pages;
  } catch (e) { toast(e.message, true); }
}

async function loadApplications() {
  const apps = await api("/api/me/applications");
  $("application-list").replaceChildren(...apps.map((a) => {
    const li = document.createElement("li");
    li.dataset.testid = "application-item";
    li.textContent = `${a.title} at ${a.company} — ${a.status}`;
    return li;
  }));
  $("applications-section").hidden = false;
}

$("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("login-error").hidden = true;
  try {
    const data = await api("/api/auth/login", { method: "POST", body: JSON.stringify({
      email: $("login-email").value, password: $("login-password").value }) });
    Object.assign(state, { token: data.token, role: data.role, name: data.name });
    ["token", "role", "name"].forEach((k) => sessionStorage.setItem(k, state[k]));
    renderAuth();
    runSearch();
  } catch (err) {
    $("login-error").textContent = err.message;
    $("login-error").hidden = false;
  }
});

$("logout").onclick = () => {
  sessionStorage.clear();
  Object.assign(state, { token: null, role: null, name: null });
  $("applications-section").hidden = true;
  renderAuth();
  runSearch();
};
$("search-form").addEventListener("submit", (e) => { e.preventDefault(); runSearch(1); });
$("prev-page").onclick = () => runSearch(state.page - 1);
$("next-page").onclick = () => runSearch(state.page + 1);
$("nav-applications").onclick = loadApplications;

renderAuth();
runSearch();
