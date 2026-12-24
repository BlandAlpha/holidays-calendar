(() => {
  const CANONICAL_BASE = "https://blandalpha.github.io/holidays-calendar/";
  const WEEKDAYS = ["周日", "周一", "周二", "周三", "周四", "周五", "周六"];
  const MONTHS_EN = [
    "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"
  ];

  const state = {
    data: null,
    year: new Date().getFullYear(),
    category: "all",
    query: "",
  };

  function getBaseUrl() {
    if (window.location.protocol.startsWith("http") && !["localhost", "127.0.0.1"].includes(window.location.hostname)) {
      const path = window.location.pathname.endsWith("/")
        ? window.location.pathname
        : window.location.pathname.replace(/[^/]*$/, "");
      return `${window.location.origin}${path}`;
    }
    return CANONICAL_BASE;
  }

  function feedHttpsUrl(relPath) {
    return `${getBaseUrl()}${relPath}`;
  }

  function feedWebcalUrl(relPath) {
    return feedHttpsUrl(relPath).replace(/^https?:\/\//, "webcal://");
  }

  function parseLocalDate(iso) {
    const [y, m, d] = iso.split("-").map(Number);
    return new Date(y, m - 1, d);
  }

  function todayLocal() {
    const now = new Date();
    return new Date(now.getFullYear(), now.getMonth(), now.getDate());
  }

  function diffDays(targetDate, baseDate) {
    const msPerDay = 24 * 60 * 60 * 1000;
    return Math.round((targetDate - baseDate) / msPerDay);
  }

  function formatRelative(days) {
    if (days === 0) return "就是今天";
    if (days === 1) return "明天";
    if (days === 2) return "后天";
    if (days > 0 && days <= 90) return `还有 ${days} 天`;
    if (days > 90) return `${days} 天后`;
    return "";
  }

  let toastTimer = null;
  function showToast(message) {
    const toast = document.getElementById("toast");
    toast.textContent = message;
    toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toast.hidden = true;
    }, 2400);
  }

  async function copyText(text, label) {
    try {
      await navigator.clipboard.writeText(text);
      showToast(`已复制${label}订阅链接`);
    } catch {
      const textarea = document.createElement("textarea");
      textarea.value = text;
      textarea.style.position = "fixed";
      textarea.style.opacity = "0";
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand("copy");
      textarea.remove();
      showToast(`已复制${label}订阅链接`);
    }
  }

  function initTheme() {
    const root = document.documentElement;
    const saved = localStorage.getItem("holidays-theme");
    if (saved === "light" || saved === "dark") {
      root.dataset.theme = saved;
    }

    const toggle = document.getElementById("theme-toggle");
    toggle.addEventListener("click", () => {
      const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
      const current = root.dataset.theme || (prefersDark ? "dark" : "light");
      const next = current === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      localStorage.setItem("holidays-theme", next);
    });
  }

  function renderUrls() {
    const mainHttps = feedHttpsUrl("holidays.ics");
    const mainWebcal = feedWebcalUrl("holidays.ics");
    document.getElementById("main-ics-url").textContent = mainHttps;
    document.getElementById("btn-apple-sub").href = mainWebcal;

    document.querySelectorAll("[data-copy-path]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const rel = btn.getAttribute("data-copy-path");
        copyText(feedHttpsUrl(rel), rel === "holidays.ics" ? "完整日历" : "分类日历");
      });
    });
  }

  function renderSpotlight() {
    const today = todayLocal();
    const todayLabel = document.getElementById("today-label");
    todayLabel.textContent = `${today.getFullYear()} 年 ${today.getMonth() + 1} 月 ${today.getDate()} 日 ${WEEKDAYS[today.getDay()]}`;

    const upcoming = state.data.events
      .map((ev) => {
        const dt = parseLocalDate(ev.date);
        return { ...ev, dt, days: diffDays(dt, today) };
      })
      .filter((ev) => ev.days >= 0)
      .slice(0, 4);

    const container = document.getElementById("spotlight-list");
    if (!upcoming.length) {
      container.innerHTML = `<p class="loading-hint">当前年份区间外暂无近期节日。</p>`;
      return;
    }

    container.innerHTML = upcoming
      .map((ev) => {
        const dateStr = `${ev.month}月${ev.day}日 · ${WEEKDAYS[ev.dt.getDay()]}`;
        const chip = ev.days === 0 ? "今天" : ev.days === 1 ? "明天" : `${ev.days} 天后`;
        return `
          <div class="spotlight-row ${ev.days === 0 ? "is-today" : ""}">
            <div class="spotlight-left">
              <span class="spotlight-emoji" aria-hidden="true">${ev.emoji}</span>
              <div>
                <p class="spotlight-title">${ev.name}</p>
                <p class="spotlight-sub">${dateStr} · ${ev.en_name}</p>
              </div>
            </div>
            <span class="countdown-chip">${chip}</span>
          </div>
        `;
      })
      .join("");
  }

  function renderFeeds() {
    const grid = document.getElementById("feeds-grid");
    const countsByCat = {};
    for (const def of state.data.definitions) {
      countsByCat[def.category] = (countsByCat[def.category] || 0) + 1;
    }

    grid.innerHTML = state.data.categories
      .map((cat) => {
        const webcal = feedWebcalUrl(cat.feed_path);
        const count = countsByCat[cat.id] || 0;
        return `
          <article class="feed-card">
            <div class="feed-card-top">
              <span class="feed-dot-title">
                <span class="cat-dot" style="background-color: ${cat.color}" aria-hidden="true"></span>
                <span>${cat.name}</span>
              </span>
              <span class="feed-count">${count} 个/年</span>
            </div>
            <p class="feed-desc">${cat.description}</p>
            <div class="feed-actions">
              <a class="feed-btn" href="${webcal}">订阅此分类</a>
              <button class="feed-btn" type="button" data-copy-feed="${cat.feed_path}" data-copy-label="${cat.short}">复制链接</button>
              <a class="feed-btn" href="${cat.feed_path}" download>下载</a>
            </div>
          </article>
        `;
      })
      .join("");

    grid.querySelectorAll("[data-copy-feed]").forEach((btn) => {
      btn.addEventListener("click", () => {
        copyText(
          feedHttpsUrl(btn.getAttribute("data-copy-feed")),
          `「${btn.getAttribute("data-copy-label")}」`
        );
      });
    });
  }

  function renderYearControl() {
    const { start_year, end_year } = state.data.meta;
    const select = document.getElementById("year-select");
    const prevBtn = document.getElementById("year-prev");
    const nextBtn = document.getElementById("year-next");

    if (state.year < start_year || state.year > end_year) {
      state.year = Math.min(Math.max(state.year, start_year), end_year);
    }

    select.innerHTML = "";
    for (let y = start_year; y <= end_year; y++) {
      const opt = document.createElement("option");
      opt.value = String(y);
      opt.textContent = `${y} 年`;
      if (y === state.year) opt.selected = true;
      select.appendChild(opt);
    }

    const syncButtons = () => {
      select.value = String(state.year);
      prevBtn.disabled = state.year <= start_year;
      nextBtn.disabled = state.year >= end_year;
    };

    select.addEventListener("change", () => {
      state.year = Number(select.value);
      syncButtons();
      renderAlmanac();
    });

    prevBtn.addEventListener("click", () => {
      if (state.year > start_year) {
        state.year -= 1;
        syncButtons();
        renderAlmanac();
      }
    });

    nextBtn.addEventListener("click", () => {
      if (state.year < end_year) {
        state.year += 1;
        syncButtons();
        renderAlmanac();
      }
    });

    syncButtons();
  }

  function renderCategoryTabs() {
    const container = document.getElementById("category-tabs");
    const tabs = [
      { id: "all", label: "全部节日" },
      ...state.data.categories.map((c) => ({ id: c.id, label: c.short })),
    ];

    container.innerHTML = tabs
      .map(
        (t) => `
          <button
            class="filter-tab"
            type="button"
            role="tab"
            aria-selected="${t.id === state.category}"
            data-cat-tab="${t.id}"
          >${t.label}</button>
        `
      )
      .join("");

    container.querySelectorAll("[data-cat-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.category = btn.getAttribute("data-cat-tab");
        container.querySelectorAll("[data-cat-tab]").forEach((b) => {
          b.setAttribute("aria-selected", String(b === btn));
        });
        renderAlmanac();
      });
    });
  }

  function renderAlmanac() {
    const today = todayLocal();
    const catMap = Object.fromEntries(state.data.categories.map((c) => [c.id, c]));
    const q = state.query.trim().toLowerCase();

    const filtered = state.data.events.filter((ev) => {
      if (ev.year !== state.year) return false;
      if (state.category !== "all" && ev.category !== state.category) return false;
      if (!q) return true;
      const haystack = `${ev.name} ${ev.en_name} ${ev.rule_label} ${ev.description} ${ev.month}月`.toLowerCase();
      return haystack.includes(q);
    });

    const resultCount = document.getElementById("result-count");
    resultCount.textContent = `${state.year} 年共展示 ${filtered.length} 个节日`;

    const container = document.getElementById("months-container");
    if (!filtered.length) {
      container.innerHTML = `<div class="empty-state">没有找到匹配的节日，可以换个关键词或切换分类试试。</div>`;
      return;
    }

    const byMonth = new Map();
    for (const ev of filtered) {
      if (!byMonth.has(ev.month)) byMonth.set(ev.month, []);
      byMonth.get(ev.month).push(ev);
    }

    let firstUpcomingId = null;
    const html = [];

    for (const [month, items] of byMonth.entries()) {
      const cardsHtml = items
        .map((ev) => {
          const dt = parseLocalDate(ev.date);
          const days = diffDays(dt, today);
          const rel = formatRelative(days);
          const isNext = days >= 0 && firstUpcomingId === null;
          if (isNext) firstUpcomingId = `ev-${ev.slug}-${ev.date}`;
          const dateBadge = `${String(ev.month).padStart(2, "0")}.${String(ev.day).padStart(2, "0")}`;
          return `
            <article class="holiday-card ${isNext ? "is-upcoming" : ""}" id="ev-${ev.slug}-${ev.date}">
              <div class="holiday-top">
                <span class="date-pill">
                  <span>${dateBadge}</span>
                  <span class="date-weekday">${WEEKDAYS[dt.getDay()]}</span>
                </span>
                <span class="cat-badge" data-cat="${ev.category}">${catMap[ev.category].short}</span>
              </div>
              <div class="holiday-name-row">
                <h3 class="holiday-title">${ev.emoji} ${ev.name}</h3>
                <span class="holiday-en">${ev.en_name}</span>
              </div>
              <p class="holiday-desc">${ev.description}</p>
              <div class="holiday-foot">
                <span>${ev.rule_label}</span>
                ${rel ? `<span class="rel-tag">${rel}</span>` : ""}
              </div>
            </article>
          `;
        })
        .join("");

      html.push(`
        <section class="month-group" aria-label="${month}月节日">
          <div class="month-label">
            <span class="month-num">${month} 月</span>
            <span class="month-en">${MONTHS_EN[month - 1]}</span>
          </div>
          <div class="month-cards">${cardsHtml}</div>
        </section>
      `);
    }

    container.innerHTML = html.join("");
  }

  function bindControls() {
    const searchInput = document.getElementById("search-input");
    searchInput.addEventListener("input", () => {
      state.query = searchInput.value;
      renderAlmanac();
    });

    document.getElementById("btn-jump-upcoming").addEventListener("click", () => {
      const today = todayLocal();
      const nextEv = state.data.events.find((ev) => diffDays(parseLocalDate(ev.date), today) >= 0);
      if (!nextEv) return;

      state.year = nextEv.year;
      state.category = "all";
      state.query = "";
      document.getElementById("search-input").value = "";
      document.getElementById("year-select").value = String(state.year);
      document.querySelectorAll("[data-cat-tab]").forEach((b) => {
        b.setAttribute("aria-selected", String(b.getAttribute("data-cat-tab") === "all"));
      });
      renderAlmanac();

      const target = document.getElementById(`ev-${nextEv.slug}-${nextEv.date}`);
      if (target) {
        target.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    });
  }

  async function bootstrap() {
    initTheme();
    renderUrls();

    try {
      const res = await fetch("data/holidays.json");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      state.data = await res.json();

      const { start_year, end_year, holiday_count, event_count } = state.data.meta;
      document.getElementById("stat-types").textContent = String(holiday_count);
      document.getElementById("stat-years").textContent = String(end_year - start_year + 1);
      document.getElementById("stat-events").textContent = String(event_count);

      // Default to upcoming year if we're in the final days of December and all holidays passed
      const today = todayLocal();
      const nextEv = state.data.events.find((ev) => diffDays(parseLocalDate(ev.date), today) >= 0);
      if (nextEv) {
        state.year = nextEv.year;
      }

      renderSpotlight();
      renderFeeds();
      renderYearControl();
      renderCategoryTabs();
      bindControls();
      renderAlmanac();
    } catch (err) {
      document.getElementById("months-container").innerHTML =
        `<div class="empty-state">加载节日数据失败（${err.message}），请刷新页面重试。</div>`;
    }
  }

  bootstrap();
})();
