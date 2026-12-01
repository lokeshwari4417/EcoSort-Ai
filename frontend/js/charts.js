/**
 * EcoSort AI — Chart.js Visualization Helpers (Light Theme)
 */

let categoryChartInstance = null;
let weeklyChartInstance = null;
let trainingCurveChartInstance = null;

const CATEGORY_COLORS = {
  Plastic: "#16A34A",
  Paper: "#34D399",
  Cardboard: "#86EFAC",
  Metal: "#0EA5E9",
  Glass: "#14B8A6",
  Organic: "#65A30D",
  "General Trash": "#94A3B8",
};

export function renderDashboardCharts(analytics) {
  if (typeof window.Chart === "undefined") return;

  const catCanvas = document.getElementById("categoryDistributionChart");
  const weekCanvas = document.getElementById("weeklyActivityChart");
  if (!catCanvas || !weekCanvas) return;

  const labels = Object.keys(analytics.counts);
  const values = Object.values(analytics.counts);
  const colors = labels.map((l) => CATEGORY_COLORS[l] || "#64748B");

  if (categoryChartInstance) categoryChartInstance.destroy();
  categoryChartInstance = new window.Chart(catCanvas, {
    type: "doughnut",
    data: {
      labels,
      datasets: [
        {
          data: values,
          backgroundColor: colors,
          borderColor: "#FFFFFF",
          borderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: "bottom",
          labels: { color: "#172B24", padding: 14, usePointStyle: true },
        },
      },
    },
  });

  if (weeklyChartInstance) weeklyChartInstance.destroy();
  weeklyChartInstance = new window.Chart(weekCanvas, {
    type: "bar",
    data: {
      labels: analytics.weeklyLabels,
      datasets: [
        {
          label: "Classifications",
          data: analytics.weeklyCounts,
          backgroundColor: "#16A34A",
          borderRadius: 8,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          beginAtZero: true,
          ticks: { stepSize: 1, color: "#64748B" },
          grid: { color: "#E2E8F0" },
        },
        x: {
          ticks: { color: "#64748B" },
          grid: { display: false },
        },
      },
      plugins: {
        legend: { display: false },
      },
    },
  });
}

export function renderTrainingHistoryChart(history) {
  if (typeof window.Chart === "undefined") return;
  const canvas = document.getElementById("modelTrainingCurveChart");
  if (!canvas || !history || !Array.isArray(history.accuracy)) return;

  const epochs = history.accuracy.map((_, idx) => `E${idx + 1}`);
  if (trainingCurveChartInstance) trainingCurveChartInstance.destroy();

  trainingCurveChartInstance = new window.Chart(canvas, {
    type: "line",
    data: {
      labels: epochs,
      datasets: [
        {
          label: "Train Accuracy",
          data: history.accuracy.map((v) => Math.round(v * 1000) / 10),
          borderColor: "#166534",
          backgroundColor: "rgba(22, 101, 52, 0.08)",
          tension: 0.25,
          fill: true,
        },
        {
          label: "Validation Accuracy",
          data: (history.val_accuracy || []).map((v) => Math.round(v * 1000) / 10),
          borderColor: "#34D399",
          backgroundColor: "rgba(52, 211, 153, 0.1)",
          tension: 0.25,
          fill: true,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          min: 0,
          max: 100,
          ticks: { callback: (val) => `${val}%`, color: "#64748B" },
          grid: { color: "#E2E8F0" },
        },
        x: {
          ticks: { color: "#64748B" },
          grid: { display: false },
        },
      },
      plugins: {
        legend: {
          position: "top",
          labels: { color: "#172B24", usePointStyle: true },
        },
      },
    },
  });
}
