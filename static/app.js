const form = document.getElementById("search-form");
const input = document.getElementById("query");
const statusEl = document.getElementById("status");
const sourcesPanelEl = document.getElementById("sources-panel");
const sourcesListEl = document.getElementById("sources-list");
const resultsEl = document.getElementById("results");
const sellGrid = document.getElementById("sell-grid");
const buyGrid = document.getElementById("buy-grid");
const sellCountEl = document.getElementById("sell-count");
const buyCountEl = document.getElementById("buy-count");

const yen = (n) => "¥" + n.toLocaleString("ja-JP");

function setStatus(text) {
  statusEl.hidden = !text;
  statusEl.textContent = text || "";
}

function metaLine(item) {
  return [item.number, item.rarity, item.set_name].filter(Boolean).join(" · ");
}

function buildCardTile(item, isBest) {
  const div = document.createElement("div");
  div.className = "card-tile" + (isBest ? " best" : "");

  const thumb = document.createElement("div");
  thumb.className = "thumb";
  if (item.image) {
    const img = document.createElement("img");
    img.src = item.image;
    img.alt = item.name;
    img.loading = "lazy";
    img.referrerPolicy = "no-referrer";
    img.onerror = () => {
      thumb.innerHTML = "";
      const span = document.createElement("span");
      span.className = "no-image";
      span.textContent = item.name;
      thumb.appendChild(span);
    };
    thumb.appendChild(img);
  } else {
    const span = document.createElement("span");
    span.className = "no-image";
    span.textContent = item.name;
    thumb.appendChild(span);
  }

  const info = document.createElement("div");
  info.className = "info";

  const name = document.createElement("div");
  name.className = "card-name";
  name.textContent = item.name;

  const meta = document.createElement("div");
  meta.className = "card-meta";
  meta.textContent = metaLine(item);

  info.append(name, meta);

  if (item.sell.length) {
    info.appendChild(priceGroup("sell", "Vendita", item.sell));
  }
  if (item.buy.length) {
    info.appendChild(priceGroup("buy", "Acquisto", item.buy));
  }

  div.append(thumb, info);
  return div;
}

function priceGroup(cls, label, entries) {
  const group = document.createElement("div");
  group.className = `price-group ${cls}`;

  const heading = document.createElement("div");
  heading.className = "price-group-label";
  heading.textContent = label;
  group.appendChild(heading);

  entries.forEach((entry) => {
    const row = document.createElement("a");
    row.className = "price-row";
    row.href = entry.url || "#";
    row.target = "_blank";
    row.rel = "noopener";

    const site = document.createElement("span");
    site.className = "price-site";
    site.textContent = entry.site;

    const value = document.createElement("span");
    value.className = "price-value";
    value.textContent = yen(entry.price);

    row.append(site, value);
    group.appendChild(row);
  });

  return group;
}

function renderCards(grid, countEl, items, total) {
  grid.innerHTML = "";
  if (!items.length) {
    const p = document.createElement("p");
    p.className = "stat-sub";
    p.textContent = "Nessun risultato.";
    grid.appendChild(p);
    countEl.textContent = "";
    return;
  }
  items.forEach((item, i) => grid.appendChild(buildCardTile(item, i === 0)));
  countEl.textContent = items.length < total ? `(${items.length} di ${total})` : `(${total})`;
}

function sourceLink(label, side) {
  const a = document.createElement("a");
  a.className = "source-link";
  a.href = side.source_url;
  a.target = "_blank";
  a.rel = "noopener";
  a.textContent = `${label} ↗`;
  return a;
}

function renderSources(sources) {
  sourcesListEl.innerHTML = "";
  sources.forEach((src) => {
    const row = document.createElement("div");
    row.className = "source-row";

    const name = document.createElement("span");
    name.className = "source-name";
    name.textContent = src.label;
    row.appendChild(name);

    [["Vendita", src.sell], ["Acquisto", src.buy]].forEach(([label, side]) => {
      if (side.source_url) {
        row.appendChild(sourceLink(label, side));
      } else {
        const span = document.createElement("span");
        span.className = "source-unavailable";
        span.textContent = `${label}: non disponibile`;
        row.appendChild(span);
      }
    });

    const errors = [...new Set([src.sell.error, src.buy.error].filter(Boolean))];
    if (errors.length) {
      const err = document.createElement("div");
      err.className = "source-error";
      err.textContent = errors.join(" — ");
      row.appendChild(err);
    }

    sourcesListEl.appendChild(row);
  });
  sourcesPanelEl.hidden = sources.length === 0;
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const q = input.value.trim();
  if (!q) return;

  form.querySelector("button").disabled = true;
  resultsEl.hidden = true;
  sourcesPanelEl.hidden = true;
  setStatus("Ricerca in corso…");

  try {
    const resp = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const data = await resp.json();

    renderSources(data.sources);
    renderCards(sellGrid, sellCountEl, data.ranked.sell, data.totals.sell);
    renderCards(buyGrid, buyCountEl, data.ranked.buy, data.totals.buy);
    resultsEl.hidden = false;
    setStatus("");
  } catch (err) {
    setStatus(`Errore durante la ricerca: ${err.message}`);
  } finally {
    form.querySelector("button").disabled = false;
  }
});
