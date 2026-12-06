/* Charts (Chart.js) – every number comes from /api/analytics, i.e. the database */
(function () {
  if (!window.Chart) { document.querySelectorAll(".chart-box").forEach(function (b) { b.innerHTML = '<p class="muted">Charts need an internet connection (Chart.js is loaded from a CDN).</p>'; }); return; }
  var charts = {}, data = null;
  var css = function (v) { return getComputedStyle(document.documentElement).getPropertyValue(v).trim(); };
  var PALETTE = ["#4f6ef7", "#8b5cf6", "#ec4899", "#14b8a6", "#f59e0b"];
  function base() {
    var grid = css("--border"), text = css("--muted");
    return { responsive: true, maintainAspectRatio: false, animation: { duration: 700 },
      plugins: { legend: { labels: { color: text, usePointStyle: true, boxWidth: 8 } } },
      scales: { x: { ticks: { color: text }, grid: { display: false } }, y: { beginAtZero: true, ticks: { color: text, precision: 0 }, grid: { color: grid } } } };
  }
  function make(id, config) {
    var el = document.getElementById(id); if (!el) return;
    if (charts[id]) charts[id].destroy();
    charts[id] = new Chart(el, config);
  }
  function draw() {
    var w = data.weekly, m = data.monthly, text = css("--muted"), surface = css("--surface");
    make("weeklyChart", { type: "bar", data: { labels: w.labels, datasets: [
      { label: "Completed", data: w.completed, backgroundColor: "#8b5cf6", borderRadius: 6 },
      { label: "Created", data: w.created, backgroundColor: "#4f6ef7", borderRadius: 6 }] }, options: base() });
    make("monthlyChart", { type: "line", data: { labels: m.labels, datasets: [
      { label: "Completed", data: m.completed, borderColor: "#8b5cf6", backgroundColor: "rgba(139,92,246,.18)", fill: true, tension: .4 },
      { label: "Created", data: m.created, borderColor: "#4f6ef7", tension: .4 }] }, options: base() });
    var pie = function (set, colors) { return { type: "doughnut", data: { labels: set.labels, datasets: [{ data: set.values, backgroundColor: colors, borderColor: surface, borderWidth: 3 }] },
      options: { responsive: true, maintainAspectRatio: false, cutout: "62%", plugins: { legend: { position: "bottom", labels: { color: text, usePointStyle: true } } } } }; };
    make("categoryChart", pie(data.category, PALETTE.concat(["#ef4444"])));
    make("priorityChart", pie(data.priority, ["#ef4444", "#f59e0b", "#16a34a"]));
    make("studyChart", { type: "bar", data: { labels: data.study.labels, datasets: [{ label: "Minutes studied", data: data.study.values, backgroundColor: "#14b8a6", borderRadius: 6 }] }, options: base() });
  }
  window.refreshCharts = function () { if (data) draw(); };
  fetch("/api/analytics", { headers: { "X-Requested-With": "fetch" } }).then(function (r) { return r.json(); }).then(function (d) { data = d; draw(); });
})();
