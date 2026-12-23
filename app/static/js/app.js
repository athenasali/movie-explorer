(() => {
  const data = JSON.parse(document.getElementById("user-data").textContent);
  let lists = data.lists;
  const $ = (s, root=document) => root.querySelector(s);
  const read = name => lists[name] || [];
  let toastTimer;
  function notify(message) {
    const toast = $("#toast"); if (!toast) return;
    toast.textContent = message; toast.classList.add("visible");
    clearTimeout(toastTimer); toastTimer = setTimeout(() => toast.classList.remove("visible"), 2200);
  }
  async function toggleList(listName, id) {
    if (!data.loggedIn) { location.href = "/account/login"; return; }
    try {
      const res = await fetch(`/api/lists/${listName}/${encodeURIComponent(id)}`, {
        method: "POST", headers: { "X-CSRF-Token": $('meta[name="csrf"]').content } });
      if (!res.ok) throw new Error(res.status);
      lists = await res.json();
    } catch { notify("ذخیره نشد؛ دوباره امتحان کن."); return; }
    notify(read(listName).some(item => item.id === id) ? "به فهرست اضافه شد." : "از فهرست حذف شد.");
    renderLibrary(); renderReports(); renderHomeStats(); updateSaveButtons();
  }
  function updateSaveButtons() {
    document.querySelectorAll("[data-save]").forEach(button => {
      const active = read(button.dataset.save).some(item => item.id === button.dataset.id);
      button.classList.toggle("saved", active);
      if (button.matches(".mini-action, .save-button")) button.textContent = active ? (button.dataset.save === "favorites" ? "♥" : "✓") : (button.dataset.save === "favorites" ? "♡" : "＋");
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
        <div class="catalog-info"><div><h3>${escapeHtml(movie.title)}</h3><p>${escapeHtml(String(movie.year || ""))}</p><small>${escapeHtml(movie.genre || "")}</small></div>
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
    const denominator = queue + watched || 1;
    const wp = Math.round(watched / denominator * 100), qp = 100 - wp;
    $("#watched-percent").textContent = wp.toLocaleString("fa-IR") + "٪";
    $("#watchlist-percent").textContent = qp.toLocaleString("fa-IR") + "٪";
    $("#watched-bar").style.width = wp + "%"; $("#watchlist-bar").style.width = qp + "%";
  }
  function escapeHtml(value) { return String(value).replace(/[&<>"']/g, c => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[c])); }
  document.querySelectorAll("[data-save]").forEach(button => button.addEventListener("click", () => toggleList(button.dataset.save, button.dataset.id)));
  const menuButton = $("#mobile-menu-button"), drawer = $("#mobile-drawer");
  menuButton?.addEventListener("click", () => { drawer.hidden = !drawer.hidden; });
  document.addEventListener("click", event => { if (drawer && !drawer.hidden && !drawer.contains(event.target) && event.target !== menuButton) drawer.hidden = true; });
  updateSaveButtons(); renderLibrary(); renderReports(); renderHomeStats();
})();