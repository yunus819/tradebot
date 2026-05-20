const scanButton = document.querySelector("#scanButton");
const topInput = document.querySelector("#topInput");
const batchInput = document.querySelector("#batchInput");
const statusEl = document.querySelector("#status");
const scannedCountEl = document.querySelector("#scannedCount");
const signalCountEl = document.querySelector("#signalCount");
const bestScoreEl = document.querySelector("#bestScore");
const signalsBody = document.querySelector("#signalsBody");
const watchlistBody = document.querySelector("#watchlistBody");

let allResults = [];

function fmt(value) {
  if (value === null || value === undefined) return "-";
  if (typeof value === "number") {
    if (Math.abs(value) >= 100) return value.toFixed(2);
    if (Math.abs(value) >= 1) return value.toFixed(4);
    return value.toPrecision(4);
  }
  return value;
}

function directionCell(direction) {
  const label = direction || "wait";
  return `<span class="pill ${label}">${label}</span>`;
}

function timeframeSummary(item, field) {
  if (!item.timeframes) return "-";
  return item.timeframes.map((tf) => `${tf.timeframe}: ${tf[field]}`).join("<br>");
}

function render() {
  const validResults = allResults.filter((item) => item.direction !== "error");
  const signals = validResults.filter((item) => item.direction === "long" || item.direction === "short");
  const watchlist = [...validResults].sort((a, b) => b.score - a.score).slice(0, 20);
  const best = watchlist[0];

  scannedCountEl.textContent = String(allResults.length);
  signalCountEl.textContent = String(signals.length);
  bestScoreEl.textContent = best ? `${best.score}/${best.threshold}` : "-";

  signalsBody.innerHTML = signals.length
    ? signals
        .map(
          (item) => `
            <tr>
              <td>${item.rank}</td>
              <td>${item.symbol}</td>
              <td>${directionCell(item.direction)}</td>
              <td>${item.score}/${item.threshold}</td>
              <td>${fmt(item.entry)}</td>
              <td>${fmt(item.stop_loss)}</td>
              <td>${fmt(item.take_profit)}</td>
              <td class="muted">${(item.reasons || []).join("<br>") || "-"}</td>
            </tr>
          `,
        )
        .join("")
    : `<tr><td colspan="8" class="muted">Henuz sinyal yok.</td></tr>`;

  watchlistBody.innerHTML = watchlist.length
    ? watchlist
        .map(
          (item) => `
            <tr>
              <td>${item.rank}</td>
              <td>${item.symbol}</td>
              <td>${directionCell(item.direction)}</td>
              <td>${item.score}/${item.threshold}</td>
              <td class="muted">${timeframeSummary(item, "trend")}</td>
              <td class="muted">${timeframeSummary(item, "structure")}</td>
            </tr>
          `,
        )
        .join("")
    : `<tr><td colspan="6" class="muted">Tarama baslayinca liste dolacak.</td></tr>`;
}

async function scan() {
  const top = Math.max(1, Math.min(200, Number(topInput.value) || 200));
  const batchSize = Math.max(1, Math.min(25, Number(batchInput.value) || 10));

  allResults = [];
  render();
  scanButton.disabled = true;
  statusEl.textContent = "Tarama basladi";

  try {
    for (let offset = 0; offset < top; offset += batchSize) {
      statusEl.textContent = `${offset + 1}-${Math.min(offset + batchSize, top)} taraniyor`;
      const response = await fetch(`/api/scan?top=${top}&offset=${offset}&batchSize=${batchSize}`);
      const payload = await response.json();
      if (!payload.success) {
        throw new Error(payload.error || "Tarama tamamlanamadi");
      }
      allResults.push(...payload.results);
      render();
      if (payload.next_offset === null) break;
    }
    statusEl.textContent = "Tamamlandi";
  } catch (error) {
    statusEl.textContent = `Hata: ${error.message}`;
  } finally {
    scanButton.disabled = false;
  }
}

scanButton.addEventListener("click", scan);
render();

