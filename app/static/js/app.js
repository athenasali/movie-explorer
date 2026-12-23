(() => {
  const keys = { favorites: "cinemagram:favorites", watchlist: "cinemagram:watchlist", watched: "cinemagram:watched" };
  const $ = (s, root=document) => root.querySelector(s);
  const read = key => { try { return JSON.parse(localStorage.getItem(key) || "[]"); } catch { return []; } };
  const write = (key, value) => localStorage.setItem(key, JSON.stringify(value));
  let toastTimer;
  function notify(message) {
    const toast = $("#toast"); if (!toast) return;
    toast.textContent = message; toast.classList.add("visible");
    clearTimeout(toastTimer); toastTimer = setTimeout(() => toast.classList.remove("visible"), 2200);
  }
  function movieFromButton(button) {
    return { id: button.dataset.id, title: button.dataset.title, poster: button.dataset.poster, year: button.dataset.year, genre: button.dataset.genre };
  }
  function toggleList(listName, movie) {
    const key = keys[listName]; if (!key || !movie.id) return;
    const items = read(key); const exists = items.some(item => item.id === movie.id);
    write(key, exists ? items.filter(item => item.id !== movie.id) : [...items, movie]);
    notify(exists ? "از فهرست حذف شد." : "به فهرست اضافه شد.");
    renderLibrary(); renderReports(); renderHomeStats(); updateSaveButtons();
  }
  function updateSaveButtons() {
    document.querySelectorAll("[data-save]").forEach(button => {
      const active = read(keys[button.dataset.save]).some(item => item.id === button.dataset.id);
      button.classList.toggle("saved", active);
      if (button.matches(".mini-action, .save-button")) button.textContent = active ? (button.dataset.save === "favorites" ? "♥" : "✓") : (button.dataset.save === "favorites" ? "♡" : "＋");
    });
  }
  function renderLibrary() {
    const grid = $("#library-grid"); if (!grid) return;
    const listName = grid.dataset.listType; const items = read(keys[listName]);
    const empty = $("#library-empty"); const count = $("#library-count");
    if (count) count.textContent = items.length.toLocaleString("fa-IR");
    if (empty) empty.hidden = items.length > 0;
    grid.innerHTML = items.map(movie => `
      <article class="catalog-card">
        <a class="catalog-poster" href="/movies/${encodeURIComponent(movie.id)}"><img src="${escapeHtml(movie.poster || "")}" alt="پوستر ${escapeHtml(movie.title)}"><span class="catalog-rating">ذخیره‌شده</span></a>
        <div class="catalog-info"><div><h3>${escapeHtml(movie.title)}</h3><p>${escapeHtml(String(movie.year || ""))}</p><small>${escapeHtml(movie.genre || "")}</small></div>
        <button class="mini-action remove-item" data-remove="${listName}" data-id="${escapeHtml(movie.id)}" aria-label="حذف">×</button></div>
      </article>`).join("");
    grid.querySelectorAll("[data-remove]").forEach(button => button.addEventListener("click", () => {
      write(keys[button.dataset.remove], read(keys[button.dataset.remove]).filter(item => item.id !== button.dataset.id));
      notify("عنوان از فهرست حذف شد."); renderLibrary(); renderReports();
    }));
  }
  const uniqueCount = () => new Set(Object.values(keys).flatMap(key => read(key).map(item => item.id))).size;
  function renderHomeStats() {
    if (!$("#home-total")) return;
    const total = uniqueCount();
    $("#home-total").textContent = total.toLocaleString("fa-IR");
    ["watched", "watchlist"].forEach(name => {
      const n = read(keys[name]).length;
      $(`#home-${name}`).textContent = n.toLocaleString("fa-IR");
      $(`#home-${name}-bar`).style.width = (total ? Math.round(n / total * 100) : 0) + "%";
    });
  }
  function renderReports() {
    if (!$("#report-total")) return;
    const fav = read(keys.favorites).length, queue = read(keys.watchlist).length, watched = read(keys.watched).length;
    const total = uniqueCount();
    $("#report-total").textContent = total.toLocaleString("fa-IR");
    $("#report-favorites").textContent = fav.toLocaleString("fa-IR");
    $("#report-watchlist").textContent = queue.toLocaleString("fa-IR");
    $("#report-watched").textContent = watched.toLocaleString("fa-IR");
    const denominator = queue + watched || 1;
    const wp = Math.round(watched / denominator * 100), qp = 100 - wp;
    $("#watched-percent").textContent = wp.toLocaleString("fa-IR") + "٪";
    $("#watchlist-percent").textContent = qp.toLocaleString("fa-IR") + "٪";
    $("#watched-bar").style.width = wp + "%"; $("#watchlist-bar").style.width = qp + "%";
  }
  function escapeHtml(value) { return String(value).replace(/[&<>"']/g, c => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[c])); }
  document.querySelectorAll("[data-save]").forEach(button => button.addEventListener("click", () => toggleList(button.dataset.save, movieFromButton(button))));
  const menuButton = $("#mobile-menu-button"), drawer = $("#mobile-drawer");
  menuButton?.addEventListener("click", () => { drawer.hidden = !drawer.hidden; });
  document.addEventListener("click", event => { if (drawer && !drawer.hidden && !drawer.contains(event.target) && event.target !== menuButton) drawer.hidden = true; });
  updateSaveButtons(); renderLibrary(); renderReports(); renderHomeStats();
})();