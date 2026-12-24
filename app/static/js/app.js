(() => {
  const data = JSON.parse(document.getElementById("user-data").textContent);
  let lists = data.lists;
  let ratings = data.ratings || {};
  const $ = (s, root=document) => root.querySelector(s);
  const read = name => lists[name] || [];
  let toastTimer;
  const fa = value => Number(value).toLocaleString("fa-IR");
  function notify(message) {
    const toast = $("#toast"); if (!toast) return;
    toast.textContent = message; toast.classList.add("visible");
    clearTimeout(toastTimer); toastTimer = setTimeout(() => toast.classList.remove("visible"), 2200);
  }
  async function toggleList(listName, id) {
    if (!data.loggedIn) { location.href = "/account/login"; return; }
    const triggers = [...document.querySelectorAll("[data-save]")].filter(button => button.dataset.save === listName && button.dataset.id === id);
    triggers.forEach(button => { button.disabled = true; button.setAttribute("aria-busy", "true"); button.classList.add("is-pending"); });
    let saved = false;
    try {
      const res = await fetch(`/api/lists/${listName}/${encodeURIComponent(id)}`, {
        method: "POST", headers: { "X-CSRF-Token": $('meta[name="csrf"]').content } });
      if (!res.ok) throw new Error(res.status);
      lists = await res.json();
      saved = true;
    } catch { notify("ذخیره نشد؛ دوباره امتحان کن."); }
    finally { triggers.forEach(button => { button.disabled = false; button.removeAttribute("aria-busy"); button.classList.remove("is-pending"); }); }
    if (!saved) return;
    const isSaved = read(listName).some(item => item.id === id);
    notify(isSaved ? "به فهرست اضافه شد." : "از فهرست حذف شد.");
    triggers.forEach(button => button.setAttribute("aria-label", isSaved ? "حذف از فهرست" : (listName === "favorites" ? "افزودن به علاقه‌مندی‌ها" : "افزودن به تماشای بعدی")));
    renderLibrary(); renderReports(); renderHomeStats(); updateSaveButtons();
  }
  async function requestRating(method, id, score) {
    if (!data.loggedIn) { location.href = "/account/login"; return null; }
    try {
      const res = await fetch(`/api/ratings/${encodeURIComponent(id)}`, {
        method,
        headers: { "Content-Type": "application/json", "X-CSRF-Token": $('meta[name="csrf"]').content },
        body: method === "DELETE" ? undefined : JSON.stringify({ score }) });
      if (!res.ok) throw new Error(res.status);
      const payload = await res.json();
      ratings = payload.ratings || {};
      data.ratings = ratings;
      return payload;
    } catch { notify("امتیاز ذخیره نشد؛ دوباره امتحان کن."); return null; }
  }
  function syncRatingWidgets() {
    document.querySelectorAll("[data-rating-widget]").forEach(widget => {
      const score = ratings[widget.dataset.id] || null;
      widget.querySelectorAll("[data-rate]").forEach(button => {
        const active = score === Number(button.dataset.rate);
        button.classList.toggle("active", active);
        button.setAttribute("aria-pressed", active ? "true" : "false");
      });
      const value = widget.querySelector("#rating-value");
      if (value) value.textContent = score ? fa(score) : "—";
      const clear = widget.querySelector("[data-rate-clear]");
      if (clear) clear.hidden = !score;
    });
  }
  async function setRating(widget, score) {
    const payload = await requestRating("POST", widget.dataset.id, score);
    if (!payload) return;
    syncListRating(widget.dataset.id, payload.rating);
    notify(`امتیاز ${fa(payload.rating)} از ۱۰ ثبت شد.`);
    syncRatingWidgets(); updateSaveButtons(); renderLibrary();
  }
  async function clearRating(widget) {
    const payload = await requestRating("DELETE", widget.dataset.id);
    if (!payload) return;
    syncListRating(widget.dataset.id, null);
    notify("امتیاز حذف شد.");
    syncRatingWidgets(); updateSaveButtons(); renderLibrary();
  }
  function syncListRating(id, score) {
    Object.values(lists).forEach(items => items.forEach(item => {
      if (item.id === id) item.personal_rating = score;
    }));
  }
  function updateSaveButtons() {
    document.querySelectorAll("[data-save]").forEach(button => {
      const active = read(button.dataset.save).some(item => item.id === button.dataset.id);
      button.classList.toggle("saved", active);
      button.setAttribute("aria-pressed", active ? "true" : "false");
      if (button.matches(".mini-action, .save-button")) {
        button.textContent = active ? (button.dataset.save === "favorites" ? "♥" : "✓") : (button.dataset.save === "favorites" ? "♡" : "＋");
        const title = button.dataset.title || button.closest(".movie-card, .catalog-card")?.querySelector("h3")?.textContent?.trim();
        const label = button.dataset.save === "favorites" ? "علاقه‌مندی‌ها" : "تماشای بعدی";
        button.setAttribute("aria-label", `${active ? "حذف از" : "افزودن به"} ${label}${title ? ` · ${title}` : ""}`);
      }
    });
  }
  function renderLibrary() {
    const grid = $("#library-grid"); if (!grid) return;
    const listName = grid.dataset.listType; const items = read(listName);
    const empty = $("#library-empty"); const count = $("#library-count");
    if (count) count.textContent = items.length.toLocaleString("fa-IR");
    if (empty) empty.hidden = items.length > 0;
    grid.innerHTML = items.map(movie => `
      <article class="catalog-card">
        <a class="catalog-poster" href="/movies/${encodeURIComponent(movie.id)}"><img src="${escapeHtml(movie.poster || "")}" alt="پوستر ${escapeHtml(movie.title)}"><span class="catalog-rating">ذخیره‌شده</span></a>
        <div class="catalog-info"><div><h3>${escapeHtml(movie.title)}</h3><p>${escapeHtml(String(movie.year || ""))}</p><small>${escapeHtml(movie.genre || "")}</small>${movie.personal_rating ? `<span class="personal-rating">★ امتیاز تو: ${fa(movie.personal_rating)}</span>` : ""}</div>
        <button class="mini-action remove-item" data-remove="${listName}" data-id="${escapeHtml(movie.id)}" aria-label="حذف">×</button></div>
      </article>`).join("");
    grid.querySelectorAll("[data-remove]").forEach(button =>
      button.addEventListener("click", () => toggleList(button.dataset.remove, button.dataset.id)));
  }
  const uniqueCount = () => new Set(Object.keys(lists).flatMap(name => read(name).map(item => item.id))).size;
  function renderHomeStats() {
    if (!$("#home-total")) return;
    const total = uniqueCount();
    $("#home-total").textContent = total.toLocaleString("fa-IR");
    ["watched", "watchlist"].forEach(name => {
      const n = read(name).length;
      $(`#home-${name}`).textContent = n.toLocaleString("fa-IR");
      $(`#home-${name}-bar`).style.width = (total ? Math.round(n / total * 100) : 0) + "%";
    });
  }
  function renderReports() {
    if (!$("#report-total")) return;
    const fav = read("favorites").length, queue = read("watchlist").length, watched = read("watched").length;
    const total = uniqueCount();
    $("#report-total").textContent = total.toLocaleString("fa-IR");
    $("#report-favorites").textContent = fav.toLocaleString("fa-IR");
    $("#report-watchlist").textContent = queue.toLocaleString("fa-IR");
    $("#report-watched").textContent = watched.toLocaleString("fa-IR");
    const denominator = queue + watched;
    const wp = denominator ? Math.round(watched / denominator * 100) : 0;
    const qp = denominator ? 100 - wp : 0;
    $("#watched-percent").textContent = wp.toLocaleString("fa-IR") + "٪";
    $("#watchlist-percent").textContent = qp.toLocaleString("fa-IR") + "٪";
    $("#watched-bar").style.width = wp + "%"; $("#watchlist-bar").style.width = qp + "%";
  }
  function initReportCharts() {
    const node = $("#report-data");
    if (!node || typeof Chart === "undefined") return;
    const report = JSON.parse(node.textContent);
    const palette = ["#ffd23f", "#ff5a3c", "#5aa9ff", "#7de2a7", "#c39bff", "#ff9f6b", "#55d6d2", "#f07fb0", "#a6d854", "#e8d16a"];
    const font = { family: "Vazirmatn, Tahoma, sans-serif" };
    const legend = { labels: { color: "#f3f6ff", font }, position: "bottom" };

    const genreCanvas = $("#genre-chart");
    if (genreCanvas && report.genres.length) {
      new Chart(genreCanvas, {
        type: "bar",
        data: { labels: report.genres.map(g => g.genre),
                datasets: [{ label: "تعداد عنوان", data: report.genres.map(g => g.count),
                             backgroundColor: "#ffd23f", borderRadius: 4 }] },
        options: { responsive: true, maintainAspectRatio: false,
                   plugins: { legend: { display: false } },
                   scales: { x: { ticks: { color: "#b9c4dd", font }, grid: { display: false } },
                             y: { beginAtZero: true, ticks: { precision: 0, color: "#b9c4dd", font },
                                  grid: { color: "rgba(185,196,221,.15)" } } } }
      });
    }
    const listCanvas = $("#list-chart");
    if (listCanvas && report.counts.total) {
      new Chart(listCanvas, {
        type: "doughnut",
        data: { labels: ["علاقه‌مندی‌ها", "برای تماشای بعدی", "تماشا‌شده‌ها"],
                datasets: [{ data: [report.counts.favorites, report.counts.watchlist, report.counts.watched],
                             backgroundColor: ["#ffd23f", "#5aa9ff", "#ff5a3c"], borderWidth: 0 }] },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend } }
      });
    }
    const ratingCanvas = $("#rating-chart");
    if (ratingCanvas && report.ratings.count) {
      new Chart(ratingCanvas, {
        type: "bar",
        data: { labels: report.ratings.distribution.map((_, i) => fa(i + 1)),
                datasets: [{ label: "تعداد امتیاز", data: report.ratings.distribution,
                             backgroundColor: palette, borderRadius: 4 }] },
        options: { responsive: true, maintainAspectRatio: false,
                   plugins: { legend: { display: false } },
                   scales: { x: { ticks: { color: "#b9c4dd", font }, grid: { display: false } },
                             y: { beginAtZero: true, ticks: { precision: 0, color: "#b9c4dd", font },
                                  grid: { color: "rgba(185,196,221,.15)" } } } }
      });
    }
  }
  function escapeHtml(value) { return String(value).replace(/[&<>"']/g, c => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[c])); }
  document.querySelectorAll("[data-save]").forEach(button => button.addEventListener("click", () => toggleList(button.dataset.save, button.dataset.id)));
  document.querySelectorAll("[data-rating-widget]").forEach(widget => {
    widget.querySelectorAll("[data-rate]").forEach(button =>
      button.addEventListener("click", () => setRating(widget, Number(button.dataset.rate))));
    widget.querySelector("[data-rate-clear]")?.addEventListener("click", () => clearRating(widget));
  });
  const menuButton = $("#mobile-menu-button"), drawer = $("#mobile-drawer");
  function setMenu(open) {
    if (!drawer || !menuButton) return;
    drawer.hidden = !open;
    menuButton.setAttribute("aria-expanded", String(open));
    menuButton.setAttribute("aria-label", open ? "بستن منو" : "باز کردن منو");
    menuButton.textContent = open ? "×" : "☰";
  }
  menuButton?.addEventListener("click", () => setMenu(drawer.hidden));
  drawer?.querySelectorAll("a").forEach(link => link.addEventListener("click", () => setMenu(false)));
  document.addEventListener("click", event => {
    if (drawer && !drawer.hidden && !drawer.contains(event.target) && event.target !== menuButton) setMenu(false);
  });
  document.addEventListener("keydown", event => { if (event.key === "Escape" && drawer && !drawer.hidden) { setMenu(false); menuButton?.focus(); } });

  document.querySelectorAll("[data-toggle-password]").forEach(button => {
    button.addEventListener("click", () => {
      const field = document.getElementById(button.dataset.togglePassword);
      if (!field) return;
      const visible = field.type === "password";
      field.type = visible ? "text" : "password";
      button.textContent = visible ? "پنهان" : "نمایش";
      button.setAttribute("aria-pressed", String(visible));
      button.setAttribute("aria-label", visible ? "پنهان کردن رمز عبور" : "نمایش رمز عبور");
      field.focus();
    });
  });
  document.querySelectorAll("form.auth-form").forEach(form => {
    form.addEventListener("submit", () => {
      if (!form.reportValidity()) return;
      const submit = form.querySelector('button[type="submit"]');
      if (submit) { submit.disabled = true; submit.classList.add("is-loading"); submit.dataset.originalText = submit.textContent; submit.textContent = "در حال بررسی…"; }
    });
  });
  // Search-as-you-type: suggestions are fetched from the app catalog, not a third-party service.
  document.querySelectorAll(".search-autocomplete").forEach(wrapper => {
    const input = wrapper.querySelector('input[type="search"]');
    const panel = wrapper.querySelector(".search-suggestions");
    if (!input || !panel) return;
    let timer = 0, activeIndex = -1, items = [], controller = null;
    const close = () => { panel.hidden = true; panel.replaceChildren(); activeIndex = -1; items = []; input.removeAttribute("aria-activedescendant"); input.setAttribute("aria-expanded", "false"); };
    const choose = item => { input.value = item.title; close(); input.form?.requestSubmit(); };
    const render = suggestions => {
      items = suggestions; activeIndex = -1; panel.replaceChildren();
      if (!items.length) { close(); return; }
      items.forEach((item, index) => {
        const option = document.createElement("button");
        option.type = "button"; option.className = "search-suggestion"; option.id = `search-suggestion-${index}`;
        option.setAttribute("role", "option"); option.setAttribute("aria-selected", "false");
        const title = document.createElement("strong"); title.textContent = item.title;
        const meta = document.createElement("span"); meta.textContent = [item.year, item.type].filter(Boolean).join(" · ");
        option.append(title, meta);
        option.addEventListener("mousedown", event => event.preventDefault());
        option.addEventListener("click", () => choose(item));
        panel.append(option);
      });
      panel.hidden = false;
      input.setAttribute("aria-expanded", "true");
    };
    input.addEventListener("input", () => {
      clearTimeout(timer);
      if (controller) controller.abort();
      const query = input.value.trim();
      if (query.length < 2) { close(); return; }
      timer = setTimeout(async () => {
        controller = new AbortController();
        try {
          const response = await fetch(`/api/discover?q=${encodeURIComponent(query)}`, { signal: controller.signal, headers: { "Accept": "application/json" } });
          if (!response.ok) throw new Error("suggestions unavailable");
          const payload = await response.json();
          if (input.value.trim() === query) render(payload.suggestions || []);
        } catch (error) { if (error.name !== "AbortError") close(); }
      }, 180);
    });
    input.addEventListener("keydown", event => {
      if (panel.hidden || !items.length) return;
      const options = [...panel.querySelectorAll("[role=option]")];
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault(); activeIndex = (activeIndex + (event.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
        options.forEach((option, index) => { option.setAttribute("aria-selected", String(index === activeIndex)); option.classList.toggle("active", index === activeIndex); });
        input.setAttribute("aria-activedescendant", options[activeIndex].id);
      } else if (event.key === "Enter" && activeIndex >= 0) { event.preventDefault(); choose(items[activeIndex]); }
      else if (event.key === "Escape") close();
    });
    document.addEventListener("click", event => { if (!wrapper.contains(event.target)) close(); });
    input.addEventListener("blur", () => setTimeout(() => { if (!wrapper.contains(document.activeElement)) close(); }, 120));
  });

  // Keyboard shortcut: / or Ctrl/Cmd+K focuses the first visible search field.
  document.addEventListener("keydown", event => {
    const target = event.target;
    const typing = target && (target.isContentEditable || /INPUT|TEXTAREA|SELECT/.test(target.tagName));
    if (!typing && (event.key === "/" || ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k"))) {
      const search = document.querySelector('.search-autocomplete input[type="search"]') || document.querySelector('input[type="search"]');
      if (search) { event.preventDefault(); search.focus(); search.select(); }
    }
  });

  updateSaveButtons(); renderLibrary(); renderReports(); renderHomeStats(); syncRatingWidgets(); initReportCharts();
})();
