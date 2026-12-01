/**
 * EcoSort AI — Main Frontend Controller
 */
import { api } from "./api.js";
import { renderDashboardCharts, renderTrainingHistoryChart } from "./charts.js";
import { CATEGORIES, createThumbnailDataUrl, storage } from "./storage.js";

const VALID_PAGES = new Set([
  "home",
  "classify",
  "dashboard",
  "guide",
  "model-info",
  "about",
]);

const CATEGORY_ICONS = {
  Plastic: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 3h6l1 4H8l1-4z"/><path d="M8 7h8l1 12a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2L8 7z"/></svg>`,
  Paper: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>`,
  Cardboard: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg>`,
  Metal: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="6" y="3" width="12" height="18" rx="3"/><line x1="6" y1="8" x2="18" y2="8"/></svg>`,
  Glass: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10 2h4v4l3 4v10a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2V10l3-4V2z"/></svg>`,
  Organic: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10z"/><path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/></svg>`,
  "General Trash": `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/></svg>`,
};

let selectedFile = null;
let cameraStream = null;
let allGuides = [];
let activeGuideFilter = "all";

function badgeClassForStatus(status) {
  if (status === "recyclable") return "badge-recyclable";
  if (status === "compostable") return "badge-compostable";
  if (status === "unknown") return "badge-unknown";
  return "badge-residual";
}

function navigateTo(page) {
  const target = VALID_PAGES.has(page) ? page : "home";
  window.location.hash = target;

  document.querySelectorAll(".page-section").forEach((sec) => {
    sec.classList.toggle("active", sec.id === `page-${target}`);
  });
  document.querySelectorAll(".nav-link").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.nav === target);
  });

  const navLinks = document.getElementById("navLinks");
  if (navLinks) navLinks.classList.remove("open");

  if (target === "dashboard") renderDashboard();
  if (target === "guide") loadDisposalGuide();
  if (target === "model-info") loadModelInfo();

  window.scrollTo({ top: 0, behavior: "smooth" });
}

function setupNavigation() {
  document.addEventListener("click", (e) => {
    const trigger = e.target.closest("[data-nav]");
    if (!trigger) return;
    e.preventDefault();
    navigateTo(trigger.dataset.nav);
  });

  const mobileBtn = document.getElementById("mobileMenuBtn");
  const navLinks = document.getElementById("navLinks");
  if (mobileBtn && navLinks) {
    mobileBtn.addEventListener("click", () => navLinks.classList.toggle("open"));
  }

  const initialHash = window.location.hash.replace("#", "").trim();
  if (VALID_PAGES.has(initialHash)) {
    navigateTo(initialHash);
  }
}

/* ==========================================================================
   HOME PAGE
   ========================================================================== */
async function initHome() {
  const grid = document.getElementById("heroCategoryGrid");
  if (grid) {
    grid.innerHTML = CATEGORIES.map(
      (cat) => `
      <div class="hero-mini-item" data-nav="guide" style="cursor:pointer;">
        <div class="hero-mini-icon">${CATEGORY_ICONS[cat] || ""}</div>
        <div>
          <div style="font-weight:600;font-size:0.88rem;">${cat}</div>
          <div style="font-size:0.75rem;color:var(--muted);">View guide</div>
        </div>
      </div>`
    ).join("");
  }

  const dot = document.getElementById("homeStatusDot");
  const txt = document.getElementById("homeStatusText");
  try {
    const status = await api.getModelStatus();
    if (status.model_available) {
      const acc =
        typeof status.test_accuracy === "number"
          ? ` • Test Accuracy: ${(status.test_accuracy * 100).toFixed(1)}%`
          : "";
      dot.classList.remove("warn");
      txt.textContent = `MobileNetV2 Model Ready (${status.num_classes} classes${acc})`;
    } else {
      dot.classList.add("warn");
      txt.textContent = "Model file not found — run scripts/train_model.py";
    }
  } catch {
    dot.classList.add("warn");
    txt.textContent = "Backend unreachable — start the Flask server";
  }
}

/* ==========================================================================
   CLASSIFICATION PAGE
   ========================================================================== */
function setupClassifier() {
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("fileInput");
  const browseBtn = document.getElementById("browseBtn");
  const cameraBtn = document.getElementById("cameraBtn");
  const removeBtn = document.getElementById("removeImageBtn");
  const predictBtn = document.getElementById("predictBtn");
  const classifyAnotherBtn = document.getElementById("classifyAnotherBtn");

  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    cameraBtn.style.display = "none";
  }

  browseBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    fileInput.click();
  });

  dropzone.addEventListener("click", () => fileInput.click());
  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleSelectedFile(e.dataTransfer.files[0]);
    }
  });

  fileInput.addEventListener("change", () => {
    if (fileInput.files && fileInput.files[0]) {
      handleSelectedFile(fileInput.files[0]);
    }
  });

  removeBtn.addEventListener("click", resetClassifierSelection);
  classifyAnotherBtn.addEventListener("click", resetClassifierSelection);
  predictBtn.addEventListener("click", runPrediction);

  // Camera modal
  const cameraModal = document.getElementById("cameraModal");
  const cameraVideo = document.getElementById("cameraVideo");
  const closeCameraBtn = document.getElementById("closeCameraBtn");
  const cancelCameraBtn = document.getElementById("cancelCameraBtn");
  const capturePhotoBtn = document.getElementById("capturePhotoBtn");

  const stopCamera = () => {
    if (cameraStream) {
      cameraStream.getTracks().forEach((t) => t.stop());
      cameraStream = null;
    }
    cameraModal.classList.remove("open");
  };

  cameraBtn.addEventListener("click", async (e) => {
    e.stopPropagation();
    hideClassifyError();
    try {
      cameraStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment" },
      });
      cameraVideo.srcObject = cameraStream;
      cameraModal.classList.add("open");
    } catch {
      showClassifyError("Camera access was denied or is unavailable on this device.");
    }
  });

  closeCameraBtn.addEventListener("click", stopCamera);
  cancelCameraBtn.addEventListener("click", stopCamera);

  capturePhotoBtn.addEventListener("click", () => {
    const canvas = document.createElement("canvas");
    canvas.width = cameraVideo.videoWidth || 640;
    canvas.height = cameraVideo.videoHeight || 480;
    canvas.getContext("2d").drawImage(cameraVideo, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(
      (blob) => {
        if (blob) {
          const captured = new File([blob], `capture_${Date.now()}.jpg`, {
            type: "image/jpeg",
          });
          handleSelectedFile(captured);
        }
        stopCamera();
      },
      "image/jpeg",
      0.9
    );
  });
}

function showClassifyError(msg) {
  const el = document.getElementById("classifyError");
  el.textContent = msg;
  el.style.display = "block";
}

function hideClassifyError() {
  const el = document.getElementById("classifyError");
  el.style.display = "none";
}

function handleSelectedFile(file) {
  hideClassifyError();
  const allowedTypes = ["image/jpeg", "image/png", "image/webp", "image/bmp"];
  if (!allowedTypes.includes(file.type)) {
    showClassifyError("Unsupported file type. Please choose a JPG, PNG, WebP, or BMP image.");
    return;
  }
  if (file.size > 10 * 1024 * 1024) {
    showClassifyError("File exceeds 10 MB limit. Please select a smaller image.");
    return;
  }

  selectedFile = file;
  const reader = new FileReader();
  reader.onload = () => {
    document.getElementById("imagePreview").src = reader.result;
    document.getElementById("fileMetaText").textContent = `${file.name} (${(
      file.size / 1024
    ).toFixed(1)} KB)`;
    document.getElementById("dropzone").style.display = "none";
    document.getElementById("previewContainer").style.display = "block";
  };
  reader.readAsDataURL(file);
}

function resetClassifierSelection() {
  selectedFile = null;
  document.getElementById("fileInput").value = "";
  document.getElementById("dropzone").style.display = "block";
  document.getElementById("previewContainer").style.display = "none";
  document.getElementById("resultEmptyState").style.display = "block";
  document.getElementById("resultContent").style.display = "none";
  hideClassifyError();
}

async function compressImageIfNeeded(file, maxBytes = 3.5 * 1024 * 1024) {
  if (!file || file.size <= maxBytes) return file;

  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => {
        const maxDim = 1600;
        const scale = Math.min(maxDim / img.width, maxDim / img.height, 1);
        const w = Math.max(1, Math.round(img.width * scale));
        const h = Math.max(1, Math.round(img.height * scale));
        const canvas = document.createElement("canvas");
        canvas.width = w;
        canvas.height = h;
        canvas.getContext("2d").drawImage(img, 0, 0, w, h);
        canvas.toBlob(
          (blob) => {
            if (!blob || blob.size >= file.size) {
              resolve(file);
              return;
            }
            resolve(
              new File([blob], file.name.replace(/\.[^.]+$/, ".jpg"), {
                type: "image/jpeg",
              })
            );
          },
          "image/jpeg",
          0.9
        );
      };
      img.onerror = () => resolve(file);
      img.src = reader.result;
    };
    reader.onerror = () => resolve(file);
    reader.readAsDataURL(file);
  });
}

async function runPrediction() {
  if (!selectedFile) return;
  hideClassifyError();

  const loading = document.getElementById("classifyLoading");
  const predictBtn = document.getElementById("predictBtn");
  loading.style.display = "block";
  predictBtn.disabled = true;

  try {
    const uploadFile = await compressImageIfNeeded(selectedFile);
    const result = await api.predictImage(uploadFile);
    await renderPredictionResult(result, uploadFile);
  } catch (err) {
    showClassifyError(err.message || "Classification failed.");
  } finally {
    loading.style.display = "none";
    predictBtn.disabled = false;
  }
}

async function renderPredictionResult(result, file) {
  document.getElementById("resultEmptyState").style.display = "none";
  document.getElementById("resultContent").style.display = "block";

  const catEl = document.getElementById("resCategory");
  const confLabelEl = document.getElementById("resConfidenceLabel");
  const confEl = document.getElementById("resConfidence");
  const confTrackEl = document.getElementById("resConfidenceTrack");
  const barEl = document.getElementById("resConfidenceBar");
  const badgeEl = document.getElementById("resRecyclabilityBadge");
  const unknownAlert = document.getElementById("resUnknownAlert");
  const guideContainer = document.getElementById("resGuideContainer");
  const altsSectionEl = document.getElementById("resAlternativesSection");
  const altsEl = document.getElementById("resAlternatives");

  if (result.is_unknown || result.status === "rejected_unknown") {
    catEl.textContent = "Unknown / Unsupported Image";
    badgeEl.className = "badge badge-unknown";
    badgeEl.textContent = "Classification Rejected";

    confLabelEl.textContent = "Verification Status";
    confEl.textContent = "Unverified";
    confEl.style.color = "var(--warning-text)";
    confTrackEl.style.display = "none";
    barEl.style.width = "0%";

    const cand = result.unverified_candidate;
    const candNote = cand
      ? `<div style="margin-top:0.55rem;font-size:0.86rem;opacity:0.92;"><strong>Unverified Top Candidate:</strong> ${cand.category} (raw model score: ${Number(cand.probability_percent).toFixed(1)}% — rejected by reliability/OOD checks, not a confirmed classification).</div>`
      : "";
    unknownAlert.style.display = "block";
    unknownAlert.innerHTML = `<div>${result.message}</div>${candNote}`;

    altsSectionEl.style.display = "none";
    altsEl.innerHTML = "";
    guideContainer.style.display = "none";
    return;
  }

  const pct = Number(result.confidence_percent || 0).toFixed(1);
  confLabelEl.textContent = "Confidence";
  confEl.textContent = `${pct}%`;
  confEl.style.color = "var(--primary)";
  confTrackEl.style.display = "block";
  barEl.style.width = `${Math.min(100, Math.max(0, Number(pct)))}%`;
  altsSectionEl.style.display = "block";

  catEl.textContent = result.predicted_category;
  const guide = result.disposal_guide || {};
  badgeEl.className = `badge ${badgeClassForStatus(guide.recyclable_status)}`;
  badgeEl.textContent = guide.recyclability || "Classified";
  const qWarnings = result.quality_warnings || [];
  if (qWarnings.length > 0) {
    unknownAlert.style.display = "block";
    unknownAlert.textContent = `Note: ${qWarnings.join(" ")}`;
  } else {
    unknownAlert.style.display = "none";
  }
  guideContainer.style.display = "grid";

  const combinedInstructions = [
    ...(guide.preparation_instructions || []),
    ...(guide.disposal_instructions || []),
  ];
  document.getElementById("resDisposalList").innerHTML = combinedInstructions
    .map((item) => `<li>${item}</li>`)
    .join("");
  document.getElementById("resImpact").textContent = guide.environmental_impact || "";
  document.getElementById("resTipsList").innerHTML = (guide.eco_tips || [])
    .map((t) => `<li>${t}</li>`)
    .join("");

  // Save valid classification to browser LocalStorage
  const thumbnail = await createThumbnailDataUrl(file);
  storage.addRecord({
    category: result.predicted_category,
    confidence: result.confidence,
    recyclableStatus: guide.recyclable_status || "residual",
    thumbnail,
  });

  const alts = result.alternatives || [];
  altsEl.innerHTML = alts
    .map(
      (a) => `
      <div style="display:flex;align-items:center;gap:0.75rem;font-size:0.88rem;">
        <span style="min-width:110px;font-weight:500;">${a.category}</span>
        <div class="progress-track" style="height:7px;flex:1;">
          <div class="progress-fill" style="width:${a.confidence_percent}%;opacity:0.7;"></div>
        </div>
        <span style="min-width:48px;text-align:right;color:var(--muted);">${a.confidence_percent.toFixed(1)}%</span>
      </div>`
    )
    .join("");
}

/* ==========================================================================
   DASHBOARD PAGE (LOCALSTORAGE ONLY)
   ========================================================================== */
function setupDashboardControls() {
  document.getElementById("clearHistoryBtn").addEventListener("click", () => {
    storage.clearHistory();
    renderDashboard();
  });
  document.getElementById("clearAllAnalyticsBtn").addEventListener("click", () => {
    storage.clearHistory();
    renderDashboard();
  });
}

function renderDashboard() {
  const analytics = storage.getAnalytics();
  const emptyEl = document.getElementById("dashboardEmptyState");
  const contentEl = document.getElementById("dashboardContent");

  if (analytics.total === 0) {
    emptyEl.style.display = "block";
    contentEl.style.display = "none";
    return;
  }

  emptyEl.style.display = "none";
  contentEl.style.display = "block";

  document.getElementById("dashTotalCount").textContent = String(analytics.total);
  document.getElementById("dashDiversionRate").textContent = `${analytics.diversionRate.toFixed(1)}%`;
  document.getElementById("dashAvgConfidence").textContent = `${(
    analytics.avgConfidence * 100
  ).toFixed(1)}%`;
  document.getElementById("dashTopTriple").textContent = `${analytics.counts.Plastic} / ${analytics.counts.Paper} / ${analytics.counts.Organic}`;

  const countersEl = document.getElementById("dashCategoryCounters");
  countersEl.innerHTML = Object.entries(analytics.counts)
    .map(
      ([cat, count]) => `
      <div class="stat-card" style="padding:0.9rem 1rem;">
        <div class="stat-label">${cat}</div>
        <div class="stat-value" style="font-size:1.35rem;">${count}</div>
      </div>`
    )
    .join("");

  renderDashboardCharts(analytics);

  const historyEl = document.getElementById("historyList");
  historyEl.innerHTML = analytics.recent
    .map(
      (item) => `
      <div class="history-item">
        <div style="display:flex;align-items:center;gap:0.85rem;">
          ${
            item.thumbnail
              ? `<img src="${item.thumbnail}" alt="${item.category}" class="history-thumb" />`
              : `<div class="history-thumb" style="display:grid;place-items:center;color:var(--primary);">${
                  CATEGORY_ICONS[item.category] || ""
                }</div>`
          }
          <div>
            <div style="font-weight:700;">${item.category}</div>
            <div style="font-size:0.82rem;color:var(--muted);">
              ${new Date(item.timestamp).toLocaleString()} • ${(item.confidence * 100).toFixed(1)}% confidence
            </div>
          </div>
        </div>
        <div style="display:flex;align-items:center;gap:0.65rem;">
          <span class="badge ${badgeClassForStatus(item.recyclableStatus)}">${item.recyclableStatus}</span>
          <button type="button" class="btn btn-outline btn-sm" data-delete-history="${item.id}">Delete</button>
        </div>
      </div>`
    )
    .join("");

  historyEl.querySelectorAll("[data-delete-history]").forEach((btn) => {
    btn.addEventListener("click", () => {
      storage.deleteRecord(btn.dataset.deleteHistory);
      renderDashboard();
    });
  });
}

/* ==========================================================================
   DISPOSAL GUIDE PAGE
   ========================================================================== */
function setupGuideFilters() {
  document.querySelectorAll("[data-guide-filter]").forEach((pill) => {
    pill.addEventListener("click", () => {
      activeGuideFilter = pill.dataset.guideFilter;
      document
        .querySelectorAll("[data-guide-filter]")
        .forEach((p) => p.classList.toggle("active", p === pill));
      renderDisposalGuide();
    });
  });

  document.getElementById("guideSearchInput").addEventListener("input", renderDisposalGuide);
}

async function loadDisposalGuide() {
  if (allGuides.length === 0) {
    try {
      const res = await api.getDisposalGuide();
      allGuides = res.categories || [];
    } catch {
      allGuides = [];
    }
  }
  renderDisposalGuide();
}

function renderDisposalGuide() {
  const query = (document.getElementById("guideSearchInput").value || "").trim().toLowerCase();
  const filtered = allGuides.filter((g) => {
    const matchesFilter =
      activeGuideFilter === "all" || g.recyclable_status === activeGuideFilter;
    const haystack = [
      g.category,
      g.description,
      ...(g.common_examples || []),
    ]
      .join(" ")
      .toLowerCase();
    return matchesFilter && (!query || haystack.includes(query));
  });

  const grid = document.getElementById("disposalGuideGrid");
  if (filtered.length === 0) {
    grid.innerHTML = `<div class="card" style="grid-column:1/-1;text-align:center;color:var(--muted);">No matching waste categories found.</div>`;
    return;
  }

  grid.innerHTML = filtered
    .map(
      (g) => `
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.65rem;">
          <div style="display:flex;align-items:center;gap:0.6rem;">
            <div class="hero-mini-icon">${CATEGORY_ICONS[g.category] || ""}</div>
            <h3 style="margin:0;">${g.category}</h3>
          </div>
          <span class="badge ${badgeClassForStatus(g.recyclable_status)}">${g.recyclability}</span>
        </div>
        <p style="color:var(--muted);font-size:0.93rem;">${g.description}</p>
        <div style="margin-bottom:0.75rem;">
          <strong style="font-size:0.85rem;">Common Examples:</strong>
          <div style="font-size:0.87rem;color:var(--muted);">${(g.common_examples || []).join(" • ")}</div>
        </div>
        <div style="background:var(--mint-surface);border-radius:var(--radius-sm);padding:0.75rem 0.9rem;margin-bottom:0.75rem;">
          <strong style="font-size:0.85rem;color:var(--primary);">Disposal Instructions</strong>
          <ul class="clean-list" style="font-size:0.86rem;">
            ${(g.disposal_instructions || []).map((i) => `<li>${i}</li>`).join("")}
          </ul>
        </div>
        <div style="font-size:0.86rem;color:var(--muted);">
          <strong>Eco Tip:</strong> ${(g.eco_tips && g.eco_tips[0]) || ""}
        </div>
      </div>`
    )
    .join("");
}

/* ==========================================================================
   MODEL INFO PAGE
   ========================================================================== */
async function loadModelInfo() {
  const unavailEl = document.getElementById("modelInfoUnavailable");
  const contentEl = document.getElementById("modelInfoContent");

  try {
    const data = await api.getModelMetrics();
    unavailEl.style.display = "none";
    contentEl.style.display = "block";

    const ev = data.evaluation || {};
    document.getElementById("miTestAcc").textContent = `${((ev.test_accuracy || 0) * 100).toFixed(2)}%`;
    document.getElementById("miPrecision").textContent = `${((ev.weighted_precision || 0) * 100).toFixed(2)}%`;
    document.getElementById("miRecall").textContent = `${((ev.weighted_recall || 0) * 100).toFixed(2)}%`;
    document.getElementById("miF1").textContent = `${((ev.weighted_f1 || 0) * 100).toFixed(2)}%`;

    const sourcesHtml = (data.dataset?.sources || [])
      .map((s) => `<li><strong>${s.name}</strong> (${s.license})</li>`)
      .join("");

    document.getElementById("miSummaryDetails").innerHTML = `
      <div><strong>Model:</strong> ${data.model_name}</div>
      <div><strong>Architecture:</strong> ${data.architecture}</div>
      <div><strong>Trained At:</strong> ${data.trained_at ? new Date(data.trained_at).toLocaleString() : "—"}</div>
      <div><strong>Total Valid Images:</strong> ${data.dataset?.total_valid_images || "—"} (Test samples: ${ev.test_samples || "—"})</div>
      <div><strong>Supported Classes:</strong> ${(data.classes || []).join(", ")}</div>
      <div><strong>Dataset Sources:</strong><ul class="clean-list">${sourcesHtml}</ul></div>
    `;

    renderTrainingHistoryChart(data.training_history);

    const perClass = ev.per_class || {};
    document.getElementById("miPerClassTable").innerHTML = Object.entries(perClass)
      .map(
        ([cls, m]) => `
        <tr>
          <td><strong>${cls}</strong></td>
          <td>${(m.precision * 100).toFixed(1)}%</td>
          <td>${(m.recall * 100).toFixed(1)}%</td>
          <td>${(m.f1_score * 100).toFixed(1)}%</td>
          <td>${m.support}</td>
        </tr>`
      )
      .join("");

    const cmImg = document.getElementById("miConfusionImg");
    const cmMissing = document.getElementById("miConfusionMissing");
    if (data.charts?.confusion_matrix_url) {
      cmImg.src = `${api.assetUrl(data.charts.confusion_matrix_url)}?t=${Date.now()}`;
      cmImg.style.display = "block";
      cmMissing.style.display = "none";
    } else {
      cmImg.style.display = "none";
      cmMissing.style.display = "block";
    }
  } catch {
    unavailEl.style.display = "block";
    contentEl.style.display = "none";
  }
}

/* ==========================================================================
   BOOT
   ========================================================================== */
document.addEventListener("DOMContentLoaded", () => {
  setupNavigation();
  initHome();
  setupClassifier();
  setupDashboardControls();
  setupGuideFilters();
});
