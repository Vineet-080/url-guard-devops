"""Responsive Web Dashboard served at / for Login, URL Scanning, Rules CRUD, and Scan History."""

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>URL Guard — Cloud-Native Security Dashboard</title>
  <style>
    :root { --bg: #0f172a; --card: #1e293b; --border: #334155; --text: #f8fafc; --muted: #94a3b8; --accent: #38bdf8; --safe: #22c55e; --danger: #ef4444; }
    * { box-sizing: border-box; }
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); }
    .container { max-width: 1040px; margin: 0 auto; padding: 24px 16px; }
    header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 20px; }
    h1 { margin: 0; font-size: 22px; }
    .pill { padding: 4px 10px; border-radius: 999px; font-size: 12px; background: var(--card); border: 1px solid var(--border); color: var(--accent); }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; margin-bottom: 16px; }
    .card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 16px; }
    h2 { margin: 0 0 12px 0; font-size: 15px; color: var(--accent); text-transform: uppercase; letter-spacing: 0.04em; }
    input, select, button { padding: 8px 10px; border-radius: 6px; border: 1px solid var(--border); background: var(--bg); color: var(--text); font-size: 13px; }
    button { background: var(--accent); color: #082f49; font-weight: 700; cursor: pointer; border: none; }
    button.danger { background: var(--danger); color: #fff; }
    form.row { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }
    form.row input { flex: 1 1 150px; }
    table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
    th, td { text-align: left; padding: 8px 6px; border-bottom: 1px solid var(--border); word-break: break-word; }
    .safe { color: #86efac; font-weight: 700; }
    .malicious { color: #fca5a5; font-weight: 700; }
    .muted { color: var(--muted); font-size: 12px; }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>URL Guard — DevOps &amp; ML Security Dashboard</h1>
        <p class="muted">Real-time URL classification, custom allow/block rules, and scan audit log</p>
      </div>
      <span class="pill" id="authStatus">Guest Mode</span>
    </header>

    <div class="grid">
      <section class="card">
        <h2>User Authentication</h2>
        <form id="authForm" class="row">
          <input type="text" id="username" placeholder="Username" required />
          <input type="password" id="password" placeholder="Password" required />
          <button type="submit">Login</button>
          <button type="button" id="registerBtn">Register</button>
        </form>
        <div id="authMsg" class="muted">Sign in to manage allowlist/blocklist rules.</div>
      </section>

      <section class="card">
        <h2>Live URL Scanner</h2>
        <form id="scanForm" class="row">
          <input type="text" id="scanUrl" placeholder="https://example.com/login" required />
          <button type="submit">Scan URL</button>
        </form>
        <div id="scanResult" class="muted">Enter any URL to inspect via FastAPI /predict.</div>
      </section>
    </div>

    <section class="card" style="margin-bottom: 16px;">
      <h2>Custom URL Rules (CRUD)</h2>
      <form id="ruleForm" class="row">
        <input type="text" id="rulePattern" placeholder="Domain or substring (e.g., evil-phish.tk)" required />
        <select id="ruleAction">
          <option value="block">Block</option>
          <option value="allow">Allow</option>
        </select>
        <input type="text" id="ruleReason" placeholder="Reason" required />
        <button type="submit">Add Rule</button>
      </form>
      <table>
        <thead><tr><th>Pattern</th><th>Action</th><th>Reason</th><th>Actions</th></tr></thead>
        <tbody id="rulesBody"></tbody>
      </table>
    </section>

    <section class="card">
      <h2>Recent Scan History</h2>
      <table>
        <thead><tr><th>URL</th><th>Verdict</th><th>Confidence</th><th>Source</th><th>Action</th></tr></thead>
        <tbody id="historyBody"></tbody>
      </table>
    </section>
  </div>

  <script>
    let authToken = localStorage.getItem("ug_token") || "";
    const authStatus = document.getElementById("authStatus");
    const authMsg = document.getElementById("authMsg");

    function updateAuthBadge(user) {
      authStatus.textContent = user ? `Signed in: ${user}` : "Guest Mode";
    }

    async function apiFetch(path, opts = {}) {
      const headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
      if (authToken) headers["Authorization"] = `Bearer ${authToken}`;
      const res = await fetch(path, { ...opts, headers });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      return data;
    }

    document.getElementById("authForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        const res = await apiFetch("/auth/login", {
          method: "POST",
          body: JSON.stringify({
            username: document.getElementById("username").value,
            password: document.getElementById("password").value
          })
        });
        authToken = res.access_token;
        localStorage.setItem("ug_token", authToken);
        updateAuthBadge(res.username);
        authMsg.textContent = "Authenticated successfully.";
      } catch (err) {
        authMsg.textContent = err.message;
      }
    });

    document.getElementById("registerBtn").addEventListener("click", async () => {
      try {
        const res = await apiFetch("/auth/register", {
          method: "POST",
          body: JSON.stringify({
            username: document.getElementById("username").value,
            password: document.getElementById("password").value
          })
        });
        authMsg.textContent = `Registered user '${res.username}'. Click Login.`;
      } catch (err) {
        authMsg.textContent = err.message;
      }
    });

    document.getElementById("scanForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const url = document.getElementById("scanUrl").value;
      const out = document.getElementById("scanResult");
      try {
        const res = await apiFetch("/predict", { method: "POST", body: JSON.stringify({ url }) });
        out.innerHTML = `<span class="${res.prediction}">${res.prediction.toUpperCase()}</span> (${Math.round(res.confidence * 100)}%) — ${res.tip}`;
        loadHistory();
      } catch (err) {
        out.textContent = err.message;
      }
    });

    document.getElementById("ruleForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await apiFetch("/rules", {
          method: "POST",
          body: JSON.stringify({
            pattern: document.getElementById("rulePattern").value,
            action: document.getElementById("ruleAction").value,
            reason: document.getElementById("ruleReason").value
          })
        });
        document.getElementById("ruleForm").reset();
        loadRules();
      } catch (err) {
        alert(err.message);
      }
    });

    async function loadRules() {
      const rules = await apiFetch("/rules");
      const tbody = document.getElementById("rulesBody");
      tbody.innerHTML = rules.map(r => `
        <tr>
          <td>${r.pattern}</td>
          <td>${r.action.toUpperCase()}</td>
          <td>${r.reason}</td>
          <td><button class="danger" onclick="delRule(${r.id})">Delete</button></td>
        </tr>
      `).join("");
    }

    async function loadHistory() {
      const items = await apiFetch("/history");
      const tbody = document.getElementById("historyBody");
      tbody.innerHTML = items.map(i => `
        <tr>
          <td>${i.url}</td>
          <td class="${i.prediction}">${i.prediction.toUpperCase()}</td>
          <td>${Math.round(i.confidence * 100)}%</td>
          <td>${i.source}</td>
          <td><button class="danger" onclick="delScan(${i.id})">Delete</button></td>
        </tr>
      `).join("");
    }

    window.delRule = async (id) => {
      try { await apiFetch(`/rules/${id}`, { method: "DELETE" }); loadRules(); }
      catch (err) { alert(err.message); }
    };

    window.delScan = async (id) => {
      try { await apiFetch(`/history/${id}`, { method: "DELETE" }); loadHistory(); }
      catch (err) { alert(err.message); }
    };

    loadRules();
    loadHistory();
  </script>
</body>
</html>
"""
