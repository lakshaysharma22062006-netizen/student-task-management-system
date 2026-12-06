/* StudyFlow – shared behaviour: theme, menu, modal, confirmations, Kanban drag & drop, calendar */
(function () {
  var csrf = (document.querySelector('meta[name="csrf-token"]') || {}).content || "";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  // Theme toggle (saved in the database for logged-in students, and in localStorage)
  var themeBtn = $("#themeBtn");
  if (themeBtn) themeBtn.addEventListener("click", function () {
    var next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
    if ($(".sidebar") && window.refreshCharts) window.refreshCharts();
    if ($(".sidebar")) fetch("/api/theme", { method: "POST", headers: { "X-CSRFToken": csrf, "Content-Type": "application/x-www-form-urlencoded" }, body: "theme=" + next });
  });

  // Mobile sidebar
  var sidebar = $("#sidebar"), scrim = $("#scrim"), menuBtn = $("#menuBtn");
  function toggleMenu(open) { sidebar.classList.toggle("open", open); scrim.classList.toggle("show", open); }
  if (menuBtn) { menuBtn.addEventListener("click", function () { toggleMenu(!sidebar.classList.contains("open")); }); scrim.addEventListener("click", function () { toggleMenu(false); }); }

  // Quick add modal
  var qa = $("#quickAdd");
  if (qa) {
    $("#quickAddBtn").addEventListener("click", function () { qa.showModal(); var t = $("input[name=title]", qa); if (t) t.focus(); });
    $$("[data-close]", qa).forEach(function (b) { b.addEventListener("click", function () { qa.close(); }); });
    qa.addEventListener("click", function (e) { if (e.target === qa) qa.close(); });
  }

  // Confirmation before any form that has data-confirm (delete task, subject, session…)
  $$("form[data-confirm]").forEach(function (f) {
    f.addEventListener("submit", function (e) { if (!confirm(f.getAttribute("data-confirm"))) e.preventDefault(); });
  });

  // Flash messages fade out
  setTimeout(function () { $$(".alert").forEach(function (a) { a.style.transition = "opacity .5s"; a.style.opacity = 0; setTimeout(function () { a.remove(); }, 500); }); }, 5000);

  // ---------- Kanban drag & drop ----------
  var board = $(".board");
  if (board) {
    var dragged = null;
    function refresh() {
      $$(".column", board).forEach(function (c) {
        var n = $$(".kcard", c).length;
        $(".count", c).textContent = n;
        $(".col-empty", c).hidden = n > 0;
      });
    }
    $$(".kcard", board).forEach(function (card) {
      card.addEventListener("dragstart", function (e) { dragged = card; card.classList.add("dragging"); e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", card.dataset.id); });
      card.addEventListener("dragend", function () { card.classList.remove("dragging"); });
    });
    $$(".dropzone", board).forEach(function (zone) {
      zone.addEventListener("dragover", function (e) { e.preventDefault(); zone.classList.add("over"); });
      zone.addEventListener("dragleave", function () { zone.classList.remove("over"); });
      zone.addEventListener("drop", function (e) {
        e.preventDefault(); zone.classList.remove("over");
        if (!dragged) return;
        var status = zone.parentElement.dataset.status, card = dragged;
        zone.insertBefore(card, $(".col-empty", zone));
        refresh();
        fetch("/tasks/" + card.dataset.id + "/status", { method: "POST", headers: { "X-CSRFToken": csrf, "X-Requested-With": "fetch", "Content-Type": "application/x-www-form-urlencoded" }, body: "status=" + encodeURIComponent(status) })
          .then(function (r) { if (!r.ok) throw 0; return r.json(); })
          .then(function () { location.reload(); })   // reload so move-buttons match the new column
          .catch(function () { location.reload(); });
      });
    });
  }

  // ---------- Academic calendar ----------
  if ($("#calGrid")) {
    var CAT = { assignment: "#3b82f6", project: "#8b5cf6", exam: "#ef4444", practical: "#14b8a6", personal: "#f59e0b" };
    var tasks = [], sessions = [], view = "month", cursor = new Date(), selected = null;
    var iso = function (d) { return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); };
    var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
    var todayIso = iso(new Date());
    function itemsOn(day) {
      var out = tasks.filter(function (t) { return t.deadline === day; }).map(function (t) { return { c: CAT[t.category.toLowerCase()], label: t.title, done: t.status === "Completed", t: t }; });
      return out.concat(sessions.filter(function (s) { return s.study_date === day; }).map(function (s) { return { c: "#8b5cf6", label: "📖 " + s.subject, done: !!s.completed }; }));
    }
    function render() {
      var grid = $("#calGrid"), days = [], start;
      if (view === "month") {
        var first = new Date(cursor.getFullYear(), cursor.getMonth(), 1);
        start = new Date(first); start.setDate(1 - ((first.getDay() + 6) % 7));
        for (var i = 0; i < 42; i++) { var d = new Date(start); d.setDate(start.getDate() + i); days.push(d); }
        $("#calTitle").textContent = cursor.toLocaleString(undefined, { month: "long", year: "numeric" });
      } else {
        start = new Date(cursor); start.setDate(cursor.getDate() - ((cursor.getDay() + 6) % 7));
        for (var j = 0; j < 7; j++) { var w = new Date(start); w.setDate(start.getDate() + j); days.push(w); }
        $("#calTitle").textContent = days[0].toLocaleDateString(undefined, { month: "short", day: "numeric" }) + " – " + days[6].toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
      }
      grid.className = "cal-grid" + (view === "week" ? " week" : "");
      grid.innerHTML = days.map(function (d) {
        var key = iso(d), ev = itemsOn(key), max = view === "week" ? 12 : 3;
        var cls = "day" + (view === "month" && d.getMonth() !== cursor.getMonth() ? " other" : "") + (key === todayIso ? " today" : "") + (key === selected ? " sel" : "") + (ev.length ? " has" : "");
        return '<div class="' + cls + '" data-date="' + key + '"><b>' + d.getDate() + "</b>" +
          ev.slice(0, max).map(function (e) { return '<span class="ev' + (e.done ? " done" : "") + '" style="--c:' + e.c + '">' + esc(e.label) + "</span>"; }).join("") +
          (ev.length > max ? '<div class="more">+' + (ev.length - max) + " more</div>" : "") + "</div>";
      }).join("");
      $$(".day", grid).forEach(function (el) { el.addEventListener("click", function () { select(el.dataset.date); }); });
    }
    function select(day) {
      selected = day;
      $("#dayTitle").textContent = new Date(day + "T00:00:00").toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" });
      var ev = itemsOn(day), list = $("#dayList");
      list.innerHTML = ev.length ? ev.map(function (e) {
        var link = e.t ? '<a href="' + URLS.edit + "/" + e.t.id + '/edit">' + esc(e.label) + "</a>" : '<a href="' + URLS.planner + "?date=" + day + '">' + esc(e.label) + "</a>";
        var sub = e.t ? e.t.category + " · " + e.t.priority + " · " + (e.t.status === "Pending" ? "To Do" : e.t.status) : "Study session";
        return '<div class="mini"><span class="swatch" style="background:' + e.c + '"></span><div><b>' + link + "</b><small class=\"muted\">" + esc(sub) + "</small></div></div>";
      }).join("") : "Nothing scheduled for this day.";
      var add = $("#dayAdd"); add.hidden = false; add.href = URLS.add + "?deadline=" + day;
      render();
    }
    function move(n) { if (view === "month") cursor.setMonth(cursor.getMonth() + n, 1); else cursor.setDate(cursor.getDate() + 7 * n); render(); }
    $("#calPrev").onclick = function () { move(-1); }; $("#calNext").onclick = function () { move(1); };
    $("#calToday").onclick = function () { cursor = new Date(); select(todayIso); };
    $("#viewMonth").onclick = function () { view = "month"; this.classList.add("active"); $("#viewWeek").classList.remove("active"); render(); };
    $("#viewWeek").onclick = function () { view = "week"; this.classList.add("active"); $("#viewMonth").classList.remove("active"); render(); };
    fetch(URLS.tasks, { headers: { "X-Requested-With": "fetch" } }).then(function (r) { return r.json(); })
      .then(function (d) { tasks = d.tasks; sessions = d.sessions; select(todayIso); });
  }
})();
