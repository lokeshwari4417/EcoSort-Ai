/**
 * EcoSort AI — Browser LocalStorage Persistence (Zero Database)
 */

const HISTORY_KEY = "ecosort_prediction_history_v1";
const PREFS_KEY = "ecosort_ui_prefs_v1";
const MAX_HISTORY_ITEMS = 200;

export const CATEGORIES = [
  "Plastic",
  "Paper",
  "Cardboard",
  "Metal",
  "Glass",
  "Organic",
  "General Trash",
];

function safeParse(raw, fallback) {
  if (!raw) return fallback;
  try {
    return JSON.parse(raw);
  } catch {
    return fallback;
  }
}

export const storage = {
  getHistory() {
    const items = safeParse(localStorage.getItem(HISTORY_KEY), []);
    return Array.isArray(items) ? items : [];
  },

  addRecord(record) {
    const history = this.getHistory();
    const entry = {
      id: `eco_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`,
      category: record.category,
      confidence: Number(record.confidence) || 0,
      recyclableStatus: record.recyclableStatus || "residual",
      timestamp: record.timestamp || new Date().toISOString(),
      thumbnail: record.thumbnail || null,
    };
    const updated = [entry, ...history].slice(0, MAX_HISTORY_ITEMS);
    localStorage.setItem(HISTORY_KEY, JSON.stringify(updated));
    return entry;
  },

  deleteRecord(id) {
    const updated = this.getHistory().filter((item) => item.id !== id);
    localStorage.setItem(HISTORY_KEY, JSON.stringify(updated));
    return updated;
  },

  clearHistory() {
    localStorage.removeItem(HISTORY_KEY);
  },

  getAnalytics() {
    const history = this.getHistory();
    const counts = {
      Plastic: 0,
      Paper: 0,
      Cardboard: 0,
      Metal: 0,
      Glass: 0,
      Organic: 0,
      "General Trash": 0,
    };

    let confidenceSum = 0;
    let ecoDivertedCount = 0;

    for (const item of history) {
      if (Object.prototype.hasOwnProperty.call(counts, item.category)) {
        counts[item.category] += 1;
      } else {
        counts["General Trash"] += 1;
      }
      confidenceSum += Number(item.confidence) || 0;
      if (
        item.recyclableStatus === "recyclable" ||
        item.recyclableStatus === "compostable"
      ) {
        ecoDivertedCount += 1;
      }
    }

    // Build last 7 days activity counts
    const days = [];
    const dayCounts = [];
    const today = new Date();
    for (let i = 6; i >= 0; i--) {
      const d = new Date(today);
      d.setDate(today.getDate() - i);
      const isoPrefix = d.toISOString().slice(0, 10);
      const label = d.toLocaleDateString(undefined, { weekday: "short" });
      days.push(label);
      const c = history.filter(
        (h) => typeof h.timestamp === "string" && h.timestamp.startsWith(isoPrefix)
      ).length;
      dayCounts.push(c);
    }

    const total = history.length;
    return {
      total,
      counts,
      avgConfidence: total ? confidenceSum / total : 0,
      diversionRate: total ? (ecoDivertedCount / total) * 100 : 0,
      weeklyLabels: days,
      weeklyCounts: dayCounts,
      recent: history.slice(0, 15),
    };
  },

  getPrefs() {
    return safeParse(localStorage.getItem(PREFS_KEY), {});
  },

  setPref(key, value) {
    const prefs = this.getPrefs();
    prefs[key] = value;
    localStorage.setItem(PREFS_KEY, JSON.stringify(prefs));
  },
};

/**
 * Create a lightweight compressed thumbnail data URL (max 140px) for LocalStorage.
 */
export function createThumbnailDataUrl(file, maxDim = 140) {
  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => {
        const scale = Math.min(maxDim / img.width, maxDim / img.height, 1);
        const w = Math.max(1, Math.round(img.width * scale));
        const h = Math.max(1, Math.round(img.height * scale));
        const canvas = document.createElement("canvas");
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext("2d");
        ctx.drawImage(img, 0, 0, w, h);
        resolve(canvas.toDataURL("image/jpeg", 0.72));
      };
      img.onerror = () => resolve(null);
      img.src = reader.result;
    };
    reader.onerror = () => resolve(null);
    reader.readAsDataURL(file);
  });
}
