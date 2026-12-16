"use strict";

const $ = (id, root = document) => root.querySelector(`[data-testid="${id}"]`);
const PAGE_SIZE = 5;
const state = {
  token: sessionStorage.getItem("token"),
  role: sessionStorage.getItem("role"),
  name: sessionStorage.getItem("name"),
  page: 1,
};

// ---------- helpers ----------

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  const res = await fetch(path, { ...options, headers });
  const body = await res.json().catch(() => ({}));
  if (res.status === 401 && state.token) {
    signOut();
    toast("Your session expired. Sign in again.", true);
  }
  if (!res.ok) {
    const err = new Error(typeof body.detail === "string" ? body.detail : "Please check the highlighted fields.");
    err.fields = Array.isArray(body.detail) ? body.detail : [];
    throw err;
  }
  return body;
}

/** Build an element; text is always set as text, never parsed as HTML. */
function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "testid") node.dataset.testid = value;
    else if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
  use.setAttribute("href", `#i-${name}`);
  svg.append(use);
  return svg;
}

const years = (j) => `${j.min_exp}–${j.max_exp} yrs`;
const salary = (j) => (j.salary_lpa ? `₹${Number(j.salary_lpa).toLocaleString("en-IN")} LPA` : "Not disclosed");
const date = (iso) => new Date(`${iso.replace(" ", "T")}Z`).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
const statusBadge = (status, testid) => el("span", { class: `status status-${status}`, testid }, status);

function toast(message, isError = false) {
  const t = $("toast");
  t.textContent = message;
  t.className = isError ? "toast toast-error" : "toast";
  t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => (t.hidden = true), 3500);
}

function showError(testid, message) {
  const node = $(testid);
  node.textContent = message;
  node.hidden = !message;
}

/** Mark fields named in a 422 response and return one readable sentence. */
function markFields(form, err) {
  form.querySelectorAll("[aria-invalid]").forEach((f) => f.removeAttribute("aria-invalid"));
  const missing = [], problems = [];
  const sentence = (t) => t.charAt(0).toUpperCase() + t.slice(1);
  for (const item of err.fields) {
    const name = item.loc?.[item.loc.length - 1];
    const field = form.elements[name];
    const text = String(item.msg).replace(/^Value error, /, "");
    if (!field || !(field instanceof Element)) { problems.push(sentence(text)); continue; }
    field.setAttribute("aria-invalid", "true");
    const label = field.closest(".field")?.querySelector(".field-label")?.textContent.toLowerCase() ?? name;
    if (field.value.trim() === "") missing.push(label);
    else problems.push(`${sentence(label)}: ${text.toLowerCase()}`);
  }
  if (missing.length) problems.unshift(`Fill in ${missing.join(", ")}`);
  return problems.length ? `${problems.join(". ")}.` : err.message;
}

async function busy(button, work) {
  button.disabled = true;
  button.setAttribute("aria-busy", "true");
  try { return await work(); } finally {
    button.removeAttribute("aria-busy");
    button.disabled = false;
  }
}

// ---------- session ----------

function saveSession(data) {
  Object.assign(state, { token: data.token, role: data.role, name: data.name });
  ["token", "role", "name"].forEach((k) => sessionStorage.setItem(k, state[k]));
}

function signOut() {
  sessionStorage.clear();
  Object.assign(state, { token: null, role: null, name: null });
  renderAuth();
}

function renderAuth() {
  const loggedIn = Boolean(state.token);
  document.body.classList.toggle("signed-in", loggedIn);
  $("welcome").textContent = loggedIn ? `Hi, ${state.name}` : "";
  $("welcome").hidden = !loggedIn;
  $("logout").hidden = !loggedIn;
  $("nav-applications").hidden = state.role !== "seeker";
  $("nav-my-jobs").hidden = state.role !== "recruiter";
  $("nav-admin").hidden = state.role !== "admin";
  document.getElementById("account-panel").hidden = loggedIn;
  $("nav-signin").hidden = loggedIn;
}

function homeFor(role) {
  return { recruiter: "#/recruiter", admin: "#/admin" }[role] || "#/";
}

function go(hash) {
  if (location.hash === hash || (hash === "#/" && !location.hash)) route();
  else location.hash = hash;
}

// ---------- tabs ----------

function selectTab(which) {
  const tabs = { login: $("tab-login"), register: $("tab-register") };
  for (const [name, tab] of Object.entries(tabs)) {
    const active = name === which;
    tab.setAttribute("aria-selected", String(active));
    tab.tabIndex = active ? 0 : -1;
    document.getElementById(tab.getAttribute("aria-controls")).hidden = !active;
  }
}
$("tab-login").addEventListener("click", () => selectTab("login"));
$("tab-register").addEventListener("click", () => selectTab("register"));
document.querySelector(".tabs").addEventListener("keydown", (e) => {
  if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
  const next = e.target === $("tab-login") ? "register" : "login";
  selectTab(next);
  $(`tab-${next}`).focus();
});

// ---------- jobs: search ----------

function applyButton(job, testid = "apply-button") {
  const btn = el("button", { class: "btn btn-primary", type: "button", testid }, "Apply");
  btn.addEventListener("click", async () => {
    btn.disabled = true;
    try {
      await api(`/api/jobs/${job.id}/apply`, { method: "POST" });
      btn.textContent = "Applied";
      toast(`Applied to ${job.title}`);
    } catch (e) {
      btn.disabled = false;
      toast(e.message, true);
    }
  });
  return btn;
}

function jobCard(job) {
  return el("li", { class: "job-card", testid: "job-card", "data-job-id": job.id },
    el("div", { class: "job-card-main" },
      el("h2", { class: "job-title" }, el("a", { href: `#/jobs/${job.id}`, testid: "job-title" }, job.title)),
      el("p", { class: "meta" },
        el("span", { class: "meta-item", testid: "job-company" }, job.company),
        el("span", { class: "meta-item" }, icon("pin"), el("span", { testid: "job-location" }, job.location)),
        el("span", { class: "meta-item" }, icon("case"), years(job)),
        el("span", { class: "meta-item" }, icon("wallet"), salary(job))),
      el("p", { class: "sr-only", testid: "job-skills" }, job.skills.join(", ")),
      el("ul", { class: "tags", "aria-hidden": "true" }, job.skills.map((s) => el("li", { class: "tag" }, s)))),
    state.role === "seeker" ? el("div", { class: "job-card-action" }, applyButton(job)) : null);
}

async function runSearch(page = 1) {
  const params = new URLSearchParams({ q: $("search-keyword").value, page, size: PAGE_SIZE });
  if ($("search-location").value.trim()) params.set("location", $("search-location").value.trim());
  if ($("search-experience").value) params.set("experience", $("search-experience").value);
  const list = $("job-list");
  list.setAttribute("aria-busy", "true");
  try {
    const data = await api(`/api/jobs?${params}`);
    state.page = data.page;
    list.replaceChildren(...data.items.map(jobCard));
    $("result-count").textContent = data.total === 0 ? "No jobs found" : `${data.total} jobs found`;
    $("empty-results").hidden = data.total !== 0;
    $("page-info").textContent = data.total_pages ? `Page ${data.page} of ${data.total_pages}` : "";
    $("prev-page").disabled = data.page <= 1;
    $("next-page").disabled = data.page >= data.total_pages;
    document.querySelector(".pager").hidden = data.total_pages <= 1;
  } catch (e) {
    toast(e.message, true);
  } finally {
    list.removeAttribute("aria-busy");
  }
}

$("search-form").addEventListener("submit", (e) => { e.preventDefault(); runSearch(1); });
$("prev-page").addEventListener("click", () => runSearch(state.page - 1));
$("next-page").addEventListener("click", () => runSearch(state.page + 1));

// ---------- job detail ----------

async function showJob(id) {
  const job = await api(`/api/jobs/${id}`);
  document.title = `${job.title}, ${job.company}: HireLoop`;
  $("detail-title").textContent = job.title;
  $("detail-company").textContent = job.company;
  $("detail-closed").hidden = job.is_active;
  $("detail-description").textContent = job.description || "The recruiter hasn’t added a description yet.";
  $("detail-skills").replaceChildren(...job.skills.map((s) => el("li", { class: "tag" }, s)));
  $("detail-location").textContent = job.location;
  $("detail-experience").textContent = years(job);
  $("detail-salary").textContent = salary(job);
  $("detail-posted").textContent = date(job.created_at);

  const actions = [];
  if (state.role === "seeker" && job.is_active) {
    const mine = await api("/api/me/applications");
    const applied = mine.find((a) => a.job_id === job.id);
    actions.push(applied
      ? el("p", { class: "applied-note" }, "You applied. Status: ", statusBadge(applied.status))
      : applyButton(job, "detail-apply"));
  } else if (!state.token && job.is_active) {
    actions.push(el("a", { class: "btn btn-primary btn-block", href: "#/" }, "Sign in to apply"));
  } else if (state.role === "recruiter") {
    const mine = await api("/api/me/jobs");
    if (mine.some((j) => j.id === job.id)) {
      actions.push(el("a", { class: "btn btn-primary btn-block", href: `#/jobs/${job.id}/applicants` }, "View applicants"),
                   el("a", { class: "btn btn-secondary btn-block", href: `#/jobs/${job.id}/edit` }, "Edit job"));
    }
  }
  $("detail-actions").replaceChildren(...actions);
  $("detail-actions").querySelectorAll(".btn").forEach((b) => b.classList.add("btn-block"));
}

// ---------- seeker: applications ----------

async function loadApplications() {
  const apps = await api("/api/me/applications");
  $("application-list").replaceChildren(...apps.map((a) =>
    el("li", { class: "row", testid: "application-item", "data-application-id": a.id },
      el("div", { class: "row-main" },
        el("p", { class: "row-title" },
          el("a", { href: `#/jobs/${a.job_id}` }, a.title), " at ", a.company,
          el("span", { class: "sr-only" }, " — "), statusBadge(a.status, "application-status")),
        el("p", { class: "meta" },
          el("span", { class: "meta-item" }, icon("pin"), a.location),
          el("span", { class: "meta-item" }, `Applied ${date(a.created_at)}`),
          a.is_active ? null : el("span", { class: "meta-item" }, "Job closed"))))));
  $("applications-empty").hidden = apps.length > 0;
}

// ---------- recruiter: postings ----------

async function loadMyJobs() {
  const jobs = await api("/api/me/jobs");
  $("my-jobs").replaceChildren(...jobs.map((j) => {
    const closeBtn = j.is_active
      ? el("button", { class: "btn btn-ghost", type: "button", testid: "close-job" }, "Close")
      : null;
    closeBtn?.addEventListener("click", async () => {
      if (!confirm(`Close "${j.title}"? It stops appearing in search and takes no new applications.`)) return;
      try {
        await busy(closeBtn, () => api(`/api/jobs/${j.id}/close`, { method: "PATCH" }));
        toast(`Closed ${j.title}`);
        loadMyJobs();
      } catch (e) { toast(e.message, true); }
    });
    return el("tr", { testid: "my-job-row", "data-job-id": j.id },
      el("td", {}, el("a", { class: "cell-title", href: `#/jobs/${j.id}` }, j.title),
        el("span", { class: "cell-sub" }, `${j.company}, ${j.location}`)),
      el("td", {}, el("span", { class: `status status-${j.is_active ? "open" : "closed"}`, testid: "job-status" },
        j.is_active ? "open" : "closed")),
      el("td", { class: "num" }, String(j.applicants)),
      el("td", { class: "num" }, String(j.shortlisted)),
      el("td", {}, date(j.created_at)),
      el("td", { class: "cell-actions" },
        el("a", { class: "btn btn-secondary", href: `#/jobs/${j.id}/applicants`, testid: "view-applicants" }, "Applicants"),
        el("a", { class: "btn btn-ghost", href: `#/jobs/${j.id}/edit`, testid: "edit-job" }, "Edit"),
        closeBtn));
  }));
  $("my-jobs-table").hidden = jobs.length === 0;
  $("my-jobs-empty").hidden = jobs.length > 0;
}

// ---------- recruiter: job form ----------

const jobForm = $("job-form");

async function showJobForm(id) {
  jobForm.reset();
  jobForm.dataset.jobId = id ?? "";
  showError("job-form-error", "");
  jobForm.querySelectorAll("[aria-invalid]").forEach((f) => f.removeAttribute("aria-invalid"));
  document.getElementById("form-heading").textContent = id ? "Edit job" : "Post a job";
  $("job-form-submit").textContent = id ? "Save changes" : "Post job";
  if (id) {
    const job = await api(`/api/jobs/${id}`);
    for (const key of ["title", "company", "location", "min_exp", "max_exp", "salary_lpa", "description"]) {
      jobForm.elements[key].value = job[key] ?? "";
    }
    jobForm.elements.skills.value = job.skills.join(", ");
  }
  jobForm.elements.title.focus();
}

jobForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = jobForm.elements;
  const id = jobForm.dataset.jobId;
  const body = {
    title: f.title.value.trim(), company: f.company.value.trim(), location: f.location.value.trim(),
    min_exp: f.min_exp.value === "" ? null : Number(f.min_exp.value),
    max_exp: f.max_exp.value === "" ? null : Number(f.max_exp.value),
    salary_lpa: f.salary_lpa.value === "" ? null : Number(f.salary_lpa.value),
    skills: f.skills.value.split(",").map((s) => s.trim()).filter(Boolean),
    description: f.description.value.trim(),
  };
  try {
    const job = await busy($("job-form-submit"), () =>
      api(id ? `/api/jobs/${id}` : "/api/jobs", { method: id ? "PUT" : "POST", body: JSON.stringify(body) }));
    toast(id ? `Saved ${job.title}` : `Posted ${job.title}`);
    go("#/recruiter");
  } catch (err) {
    showError("job-form-error", markFields(jobForm, err));
  }
});

// ---------- recruiter: applicants ----------

async function loadApplicants(jobId) {
  const [job, people] = await Promise.all([api(`/api/jobs/${jobId}`), api(`/api/jobs/${jobId}/applicants`)]);
  $("applicants-job").textContent = `${job.title}, ${job.company}${job.is_active ? "" : " (closed)"}`;
  const decide = (a, status, row) => async (e) => {
    try {
      await busy(e.currentTarget, () => api(`/api/applications/${a.id}`, { method: "PATCH", body: JSON.stringify({ status }) }));
      a.status = status;
      row.replaceWith(applicantRow(a));
      toast(`${a.name} ${status === "shortlisted" ? "shortlisted" : "marked not selected"}`);
    } catch (err) { toast(err.message, true); }
  };
  function applicantRow(a) {
    const row = el("tr", { testid: "applicant-row", "data-application-id": a.id });
    row.append(
      el("td", {}, el("span", { class: "cell-title" }, a.name)),
      el("td", {}, el("a", { href: `mailto:${a.email}` }, a.email)),
      el("td", {}, date(a.created_at)),
      el("td", {}, statusBadge(a.status, "applicant-status")),
      el("td", { class: "cell-actions" },
        a.status === "shortlisted" ? null
          : el("button", { class: "btn btn-secondary", type: "button", testid: "shortlist-button", onclick: decide(a, "shortlisted", row) }, "Shortlist"),
        a.status === "rejected" ? null
          : el("button", { class: "btn btn-ghost", type: "button", testid: "reject-button", onclick: decide(a, "rejected", row) }, "Reject")));
    return row;
  }
  $("applicants").replaceChildren(...people.map(applicantRow));
  $("applicants-table").hidden = people.length === 0;
  $("applicants-empty").hidden = people.length > 0;
}

// ---------- admin ----------

async function loadAdmin() {
  const s = await api("/api/admin/stats");
  const rows = [
    ["Job seekers", s.users.seeker], ["Recruiters", s.users.recruiter], ["Admins", s.users.admin],
    ["Open jobs", s.jobs.open], ["Closed jobs", s.jobs.closed],
    ["Applications waiting", s.applications.applied], ["Shortlisted", s.applications.shortlisted],
    ["Not selected", s.applications.rejected],
  ];
  $("admin-counts").tBodies[0].replaceChildren(...rows.map(([label, n]) =>
    el("tr", {}, el("th", { scope: "row" }, label), el("td", { class: "num" }, String(n)))));

  const run = s.test_run;
  $("admin-test-run").replaceChildren(run
    ? el("dl", { class: "facts facts-inline" },
        el("div", {}, el("dt", {}, "Passed"), el("dd", { class: "num" }, String(run.passed))),
        el("div", {}, el("dt", {}, "Failed"), el("dd", { class: `num ${run.failed ? "text-danger" : ""}` }, String(run.failed))),
        el("div", {}, el("dt", {}, "Skipped"), el("dd", { class: "num" }, String(run.skipped))),
        el("div", {}, el("dt", {}, "Duration"), el("dd", { class: "num" }, `${run.seconds} s`)),
        run.finished_at ? el("div", {}, el("dt", {}, "Finished"), el("dd", {}, new Date(run.finished_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }))) : null)
    : el("p", { class: "muted" }, "No run recorded yet. Run make test to produce one."));

  const fc = s.fault_check;
  $("admin-faults").replaceChildren(fc
    ? el("div", {},
        el("p", { class: "panel-note" }, `${fc.caught} of ${fc.total} injected bugs caught, ${new Date(fc.finished_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}.`),
        el("table", { class: "table table-compact" },
          el("thead", {}, el("tr", {}, el("th", { scope: "col" }, "Injected bug"), el("th", { scope: "col", class: "num" }, "Failing tests"), el("th", { scope: "col" }, "Result"))),
          el("tbody", {}, fc.faults.map((f) => el("tr", {},
            el("td", {}, f.description),
            el("td", { class: "num" }, String(f.caught_by)),
            el("td", {}, el("span", { class: `status status-${f.caught_by ? "shortlisted" : "rejected"}` }, f.caught_by ? "caught" : "missed")))))))
    : el("p", { class: "muted" }, "No fault check recorded yet. Run make faults to produce one."));
}

// ---------- auth forms ----------

$("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  showError("login-error", "");
  try {
    const data = await busy($("login-submit"), () => api("/api/auth/login", { method: "POST", body: JSON.stringify({
      email: $("login-email").value.trim(), password: $("login-password").value }) }));
    saveSession(data);
    $("login-form").reset();
    renderAuth();
    go(homeFor(data.role));
  } catch (err) {
    showError("login-error", err.message);
  }
});

$("register-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = $("register-form");
  showError("register-error", "");
  const body = {
    name: form.elements.name.value.trim(), email: form.elements.email.value.trim(),
    password: form.elements.password.value, role: form.elements.role.value,
  };
  try {
    await busy($("register-submit"), async () => {
      await api("/api/auth/register", { method: "POST", body: JSON.stringify(body) });
      saveSession(await api("/api/auth/login", { method: "POST", body: JSON.stringify({ email: body.email, password: body.password }) }));
    });
    form.reset();
    renderAuth();
    toast(`Welcome to HireLoop, ${state.name}`);
    go(homeFor(state.role));
  } catch (err) {
    showError("register-error", markFields(form, err));
  }
});

$("nav-signin").addEventListener("click", async () => {
  if (location.hash && location.hash !== "#/") { location.hash = "#/"; await new Promise((r) => setTimeout(r)); }
  selectTab("login");
  $("login-email").focus();
});

$("logout").addEventListener("click", () => {
  signOut();
  selectTab("login");
  go("#/");
});

// ---------- routing ----------

const ROUTES = [
  [/^#?\/?$/, "jobs", null, () => runSearch(state.page)],
  [/^#\/jobs\/(\d+)$/, "job", null, (id) => showJob(id)],
  [/^#\/applications$/, "applications", "seeker", loadApplications],
  [/^#\/recruiter$/, "recruiter", "recruiter", loadMyJobs],
  [/^#\/post$/, "job-form", "recruiter", () => showJobForm(null)],
  [/^#\/jobs\/(\d+)\/edit$/, "job-form", "recruiter", (id) => showJobForm(id)],
  [/^#\/jobs\/(\d+)\/applicants$/, "applicants", "recruiter", (id) => loadApplicants(id)],
  [/^#\/admin$/, "admin", "admin", loadAdmin],
];

async function route() {
  const hash = location.hash || "#/";
  let view = "missing", load = null, args = [];
  for (const [re, name, role, fn] of ROUTES) {
    const m = hash.match(re);
    if (!m) continue;
    if (!role || state.role === role) [view, load, args] = [name, fn, m.slice(1)];
    break;
  }

  document.querySelectorAll(".view").forEach((v) => (v.hidden = v.dataset.view !== view));
  document.querySelectorAll(".main-nav a").forEach((a) => {
    const current = a.dataset.route === view || (view === "job-form" || view === "applicants") && a.dataset.route === "recruiter";
    if (current) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  if (view !== "job") document.title = "HireLoop: find your next job";
  try {
    await load?.(...args);
  } catch (e) {
    if (e.message === "job not found") {
      document.querySelectorAll(".view").forEach((v) => (v.hidden = v.dataset.view !== "missing"));
    } else {
      toast(e.message, true);
    }
  }
  if (route.moved) document.getElementById("main").focus({ preventScroll: true });
  route.moved = true;
  window.scrollTo(0, 0);
}

window.addEventListener("hashchange", route);
// Clicking the link for the page you're on refreshes it instead of doing nothing.
document.querySelector(".main-nav").addEventListener("click", (e) => {
  const link = e.target.closest("a");
  if (link && link.getAttribute("href") === (location.hash || "#/")) { e.preventDefault(); route(); }
});
renderAuth();
route();
