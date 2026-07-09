/* ChronoCart frontend — talks to the Flask API over /api/* */

const API_BASE = "/api";

const state = {
  token: localStorage_safe_get("chronocart_token"),
  user: null,
  watchlist: [],
};

// ---- localStorage helpers (guarded, since artifacts can't rely on it, but
// this is a real standalone deployment, not an artifact preview) ----
function localStorage_safe_get(key) {
  try { return localStorage.getItem(key); } catch { return null; }
}
function localStorage_safe_set(key, value) {
  try { localStorage.setItem(key, value); } catch {}
}
function localStorage_safe_remove(key) {
  try { localStorage.removeItem(key); } catch {}
}

// ============================================================
// API helper
// ============================================================
async function api(path, { method = "GET", body = null, auth = true } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (auth && state.token) headers["Authorization"] = `Bearer ${state.token}`;

  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : null,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

// ============================================================
// Toast
// ============================================================
function toast(message, type = "default") {
  const el = document.getElementById("toast");
  el.textContent = message;
  el.className = `toast toast-${type}`;
  el.classList.remove("hidden");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.add("hidden"), 3200);
}

// ============================================================
// Auth screen logic
// ============================================================
const authScreen = document.getElementById("auth-screen");
const dashboard = document.getElementById("dashboard");

document.querySelectorAll(".auth-tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".auth-tab").forEach((t) => t.classList.remove("active"));
    tab.classList.add("active");
    const target = tab.dataset.tab;
    document.getElementById("login-form").classList.toggle("hidden", target !== "login");
    document.getElementById("register-form").classList.toggle("hidden", target !== "register");
  });
});

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("login-error");
  errEl.textContent = "";
  const form = new FormData(e.target);
  try {
    const data = await api("/auth/login", {
      method: "POST",
      auth: false,
      body: { email: form.get("email"), password: form.get("password") },
    });
    onAuthSuccess(data);
  } catch (err) {
    errEl.textContent = err.message;
  }
});

document.getElementById("register-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("register-error");
  errEl.textContent = "";
  const form = new FormData(e.target);
  try {
    await api("/auth/register", {
      method: "POST",
      auth: false,
      body: {
        name: form.get("name"),
        email: form.get("email"),
        password: form.get("password"),
      },
    });
    const data = await api("/auth/login", {
      method: "POST",
      auth: false,
      body: { email: form.get("email"), password: form.get("password") },
    });
    onAuthSuccess(data);
  } catch (err) {
    errEl.textContent = err.message;
  }
});

function onAuthSuccess(data) {
  state.token = data.access_token;
  state.user = data.user;
  localStorage_safe_set("chronocart_token", state.token);
  enterDashboard();
}

document.getElementById("logout-btn").addEventListener("click", () => {
  state.token = null;
  state.user = null;
  localStorage_safe_remove("chronocart_token");
  dashboard.classList.add("hidden");
  authScreen.classList.remove("hidden");
});

// ============================================================
// Dashboard nav
// ============================================================
document.querySelectorAll(".nav-link").forEach((link) => {
  link.addEventListener("click", () => {
    document.querySelectorAll(".nav-link").forEach((l) => l.classList.remove("active"));
    link.classList.add("active");
    const view = link.dataset.view;
    document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
    document.getElementById(`view-${view}`).classList.add("active");
  });
});

async function enterDashboard() {
  authScreen.classList.add("hidden");
  dashboard.classList.remove("hidden");

  try {
    const me = await api("/auth/me");
    state.user = me.user;
  } catch {
    // token invalid/expired
    localStorage_safe_remove("chronocart_token");
    state.token = null;
    dashboard.classList.add("hidden");
    authScreen.classList.remove("hidden");
    return;
  }

  document.getElementById("user-name-label").textContent = state.user.name;
  document.querySelector('[name="notify_email"]').checked = state.user.notify_email;
  document.querySelector('[name="notify_push"]').checked = state.user.notify_push;

  await loadWatchlist();
}

// ============================================================
// Add product
// ============================================================
document.getElementById("add-product-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("add-product-error");
  errEl.textContent = "";
  const form = new FormData(e.target);
  const url = form.get("url").trim();
  const targetPrice = form.get("target_price");

  try {
    await api("/watchlist", {
      method: "POST",
      body: {
        url,
        target_price: targetPrice ? parseFloat(targetPrice) : null,
      },
    });
    e.target.reset();
    toast("Now tracking that product.", "success");
    await loadWatchlist();
  } catch (err) {
    errEl.textContent = err.message;
  }
});

// ============================================================
// Watchlist rendering
// ============================================================
async function loadWatchlist() {
  try {
    const data = await api("/watchlist");
    state.watchlist = data.watchlist;
    renderWatchlist();
  } catch (err) {
    toast(err.message, "error");
  }
}

function renderWatchlist() {
  const container = document.getElementById("watchlist-items");
  const emptyState = document.getElementById("watchlist-empty");

  if (!state.watchlist.length) {
    container.innerHTML = "";
    emptyState.classList.remove("hidden");
    return;
  }
  emptyState.classList.add("hidden");

  container.innerHTML = "";
  for (const item of state.watchlist) {
    container.appendChild(renderTickerRow(item));
  }
}

function renderTickerRow(item) {
  const row = document.createElement("div");
  const history = item.price_history || [];
  // history is sorted most-recent-first from the API; reverse for chronological sparkline
  const chrono = [...history].reverse();
  const prices = chrono.map((h) => h.price).filter((p) => p != null);

  const current = prices.length ? prices[prices.length - 1] : item.product.last_known_price;
  const previous = prices.length > 1 ? prices[prices.length - 2] : current;
  const delta = current != null && previous != null ? current - previous : 0;
  const deltaPct = previous ? (delta / previous) * 100 : 0;

  const isAlert =
    item.target_price != null && current != null && current <= item.target_price;

  row.className = "ticker-row" + (isAlert ? " is-alert" : "");
  row.innerHTML = `
    <div class="ticker-info">
      <div class="ticker-name">${escapeHtml(item.product.name || item.product.url)}</div>
      <div class="ticker-target">${
        item.target_price != null ? `Alert at ${formatPrice(item.target_price)}` : "No alert set"
      }</div>
    </div>
    <svg class="ticker-sparkline" viewBox="0 0 90 32" preserveAspectRatio="none"></svg>
    <div class="ticker-price ${deltaClass(delta)}">${current != null ? formatPrice(current) : "—"}</div>
    <div class="ticker-delta ${deltaClass(delta)}">${formatDelta(delta, deltaPct)}</div>
  `;

  const svg = row.querySelector(".ticker-sparkline");
  drawSparkline(svg, prices, isAlert);

  row.addEventListener("click", () => openHistoryModal(item));
  return row;
}

function deltaClass(delta) {
  if (delta < -0.005) return "price-down";
  if (delta > 0.005) return "price-up";
  return "price-flat";
}

function formatDelta(delta, pct) {
  if (Math.abs(delta) < 0.005) return "—";
  const sign = delta > 0 ? "+" : "";
  return `${sign}${delta.toFixed(2)} (${sign}${pct.toFixed(1)}%)`;
}

function formatPrice(value) {
  return "৳" + Number(value).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

// ---- tiny inline SVG sparkline, no chart library needed ----
function drawSparkline(svgEl, values, useAmber) {
  if (!values.length) return;
  const w = 90, h = 32, pad = 3;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;

  const points = values.map((v, i) => {
    const x = pad + (i / Math.max(values.length - 1, 1)) * (w - pad * 2);
    const y = h - pad - ((v - min) / range) * (h - pad * 2);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });

  const color = useAmber ? "#F2A93B" : "#5FD4C4";
  const polyline = document.createElementNS("http://www.w3.org/2000/svg", "polyline");
  polyline.setAttribute("points", points.join(" "));
  polyline.setAttribute("fill", "none");
  polyline.setAttribute("stroke", color);
  polyline.setAttribute("stroke-width", "1.75");
  polyline.setAttribute("stroke-linecap", "round");
  polyline.setAttribute("stroke-linejoin", "round");
  svgEl.appendChild(polyline);
}

// ============================================================
// History modal
// ============================================================
const modal = document.getElementById("history-modal");
let activeWatchlistItem = null;

function openHistoryModal(item) {
  activeWatchlistItem = item;
  document.getElementById("modal-product-name").textContent = item.product.name || item.product.url;
  document.getElementById("modal-product-link").href = item.product.url;

  const history = [...(item.price_history || [])].reverse();
  const prices = history.map((h) => h.price).filter((p) => p != null);
  const current = prices.length ? prices[prices.length - 1] : item.product.last_known_price;
  const lowest = prices.length ? Math.min(...prices) : null;

  document.getElementById("modal-current-price").textContent = current != null ? formatPrice(current) : "—";
  document.getElementById("modal-lowest-price").textContent = lowest != null ? formatPrice(lowest) : "—";
  document.getElementById("modal-target-price").textContent =
    item.target_price != null ? formatPrice(item.target_price) : "Not set";

  drawHistoryChart(history);
  modal.classList.remove("hidden");
}

document.getElementById("modal-close-btn").addEventListener("click", () => modal.classList.add("hidden"));
modal.addEventListener("click", (e) => {
  if (e.target === modal) modal.classList.add("hidden");
});

document.getElementById("modal-remove-btn").addEventListener("click", async () => {
  if (!activeWatchlistItem) return;
  try {
    await api(`/watchlist/${activeWatchlistItem.watchlist_id}`, { method: "DELETE" });
    modal.classList.add("hidden");
    toast("Removed from watchlist.", "default");
    await loadWatchlist();
  } catch (err) {
    toast(err.message, "error");
  }
});

function drawHistoryChart(history) {
  const canvas = document.getElementById("history-chart");
  const ctx = canvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.clientWidth || 600;
  const cssH = 220;
  canvas.width = cssW * dpr;
  canvas.height = cssH * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cssW, cssH);

  const prices = history.map((h) => h.price).filter((p) => p != null);
  if (!prices.length) {
    ctx.fillStyle = "#8B93A6";
    ctx.font = "13px Inter, sans-serif";
    ctx.fillText("No price history yet — check back after the next scrape.", 16, cssH / 2);
    return;
  }

  const pad = 28;
  const min = Math.min(...prices);
  const max = Math.max(...prices);
  const range = max - min || 1;

  // gridlines
  ctx.strokeStyle = "#28324A";
  ctx.lineWidth = 1;
  for (let i = 0; i <= 3; i++) {
    const y = pad + (i / 3) * (cssH - pad * 2);
    ctx.beginPath();
    ctx.moveTo(pad, y);
    ctx.lineTo(cssW - pad, y);
    ctx.stroke();
  }

  // line
  ctx.beginPath();
  ctx.strokeStyle = "#F2A93B";
  ctx.lineWidth = 2;
  prices.forEach((v, i) => {
    const x = pad + (i / Math.max(prices.length - 1, 1)) * (cssW - pad * 2);
    const y = cssH - pad - ((v - min) / range) * (cssH - pad * 2);
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.stroke();

  // fill under line
  ctx.lineTo(cssW - pad, cssH - pad);
  ctx.lineTo(pad, cssH - pad);
  ctx.closePath();
  ctx.fillStyle = "rgba(242, 169, 59, 0.08)";
  ctx.fill();

  // axis labels
  ctx.fillStyle = "#8B93A6";
  ctx.font = "11px JetBrains Mono, monospace";
  ctx.fillText(formatPrice(max), 4, pad + 4);
  ctx.fillText(formatPrice(min), 4, cssH - pad + 4);
}

// ============================================================
// Settings
// ============================================================
document.getElementById("settings-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = new FormData(e.target);
  try {
    await api("/auth/notification-settings", {
      method: "PUT",
      body: {
        notify_email: form.get("notify_email") === "on",
        notify_push: form.get("notify_push") === "on",
      },
    });
    const successEl = document.getElementById("settings-success");
    successEl.classList.remove("hidden");
    setTimeout(() => successEl.classList.add("hidden"), 2500);
  } catch (err) {
    toast(err.message, "error");
  }
});

// ============================================================
// Boot
// ============================================================
if (state.token) {
  enterDashboard();
}
