const $ = (selector) => document.querySelector(selector);
const sectionNames = {
  overview: "Overview",
  predict: "Predict",
  explore: "Explore",
  research: "Research",
  about: "About",
};
let testSamples = [];
let metricChart;
let renderedCharts = [];
const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function showSection(section) {
  document.querySelectorAll(".nav-link,.page-section").forEach((element) => element.classList.remove("active"));
  document.querySelectorAll(".nav-link").forEach((element) => element.removeAttribute("aria-current"));
  const button = document.querySelector(`.nav-link[data-section="${section}"]`);
  const page = document.getElementById(section);
  if (!button || !page) return;
  button.classList.add("active");
  button.setAttribute("aria-current", "page");
  page.classList.add("active");
  $("#page-title").textContent = sectionNames[section];
  window.scrollTo({ top: 0, behavior: prefersReducedMotion ? "auto" : "smooth" });
  window.requestAnimationFrame(() => renderedCharts.forEach((chart) => chart.resize()));
}

document.querySelectorAll(".nav-link").forEach((button) => {
  button.addEventListener("click", () => showSection(button.dataset.section));
});

document.querySelectorAll("[data-go]").forEach((button) => {
  button.addEventListener("click", () => showSection(button.dataset.go));
});

$("#theme-button").addEventListener("click", () => {
  document.body.classList.toggle("light");
  $("#theme-button").innerHTML = document.body.classList.contains("light")
    ? '<i data-lucide="moon"></i>'
    : '<i data-lucide="sun"></i>';
  if (window.lucide) window.lucide.createIcons();
});

function stat(label, value) {
  return `<div class="stat"><span>${label}</span><strong>${value}</strong></div>`;
}

function seasonalEncoding(dateValue) {
  const date = dateValue ? dateValue.split("-").map(Number) : [
    new Date().getFullYear(),
    new Date().getMonth() + 1,
    new Date().getDate(),
  ];
  const day = Math.floor((Date.UTC(date[0], date[1] - 1, date[2]) - Date.UTC(date[0], 0, 0)) / 86400000);
  const angle = (2 * Math.PI * day) / 365.25;
  return { sin: Math.sin(angle).toFixed(4), cos: Math.cos(angle).toFixed(4) };
}

function escapeHTML(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

function startAtmosphere() {
  const canvas = $("#atmosphere");
  if (!canvas || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const context = canvas.getContext("2d");
  let width = 0;
  let height = 0;
  let frame = 0;
  const nodes = Array.from({ length: 22 }, (_, index) => ({
    x: Math.random(),
    y: Math.random(),
    radius: 0.8 + (index % 3) * 0.35,
    speed: 0.00008 + Math.random() * 0.00016,
    phase: Math.random() * Math.PI * 2,
  }));

  function resize() {
    const rect = canvas.getBoundingClientRect();
    const scale = Math.min(window.devicePixelRatio || 1, 2);
    width = rect.width;
    height = rect.height;
    canvas.width = width * scale;
    canvas.height = height * scale;
    context.setTransform(scale, 0, 0, scale, 0, 0);
  }

  function draw(time) {
    context.clearRect(0, 0, width, height);
    nodes.forEach((node, index) => {
      const x = node.x * width;
      const y = node.y * height + Math.sin(time * node.speed + node.phase) * 9;
      context.beginPath();
      context.arc(x, y, node.radius, 0, Math.PI * 2);
      context.fillStyle = index % 4 === 0 ? "rgba(66,216,197,.62)" : "rgba(102,183,239,.44)";
      context.fill();
      nodes.slice(index + 1).forEach((other) => {
        const otherX = other.x * width;
        const otherY = other.y * height + Math.sin(time * other.speed + other.phase) * 9;
        const distance = Math.hypot(x - otherX, y - otherY);
        if (distance < 95) {
          context.beginPath();
          context.moveTo(x, y);
          context.lineTo(otherX, otherY);
          context.strokeStyle = `rgba(102,183,239,${0.08 * (1 - distance / 95)})`;
          context.stroke();
        }
      });
    });
    frame = window.requestAnimationFrame(draw);
  }

  resize();
  window.addEventListener("resize", resize);
  frame = window.requestAnimationFrame(draw);
  canvas.dataset.animationFrame = String(frame);
}

async function init() {
  const [dataset, evaluation, trends, seasonal, testRows, modelInfo] = await Promise.all([
    fetch("/api/dataset").then((response) => response.json()),
    fetch("/api/evaluation").then((response) => response.json()),
    fetch("/api/annual-trends").then((response) => response.json()),
    fetch("/api/seasonal-patterns").then((response) => response.json()),
    fetch("/api/test-samples?limit=578").then((response) => response.json()),
    fetch("/api/models").then((response) => response.json()),
  ]);

  testSamples = testRows;
  startAtmosphere();
  if (window.gsap && !prefersReducedMotion) {
    window.gsap.registerPlugin(window.ScrollTrigger);
    window.gsap.from(".hero-copy > *", {
      y: 18,
      opacity: 0,
      duration: 0.75,
      stagger: 0.09,
      ease: "power2.out",
    });
    window.gsap.from(".weather-visual", {
      scale: 0.92,
      opacity: 0,
      duration: 1,
      delay: 0.12,
      ease: "power2.out",
    });
    window.gsap.from(".pipeline-stage", {
      y: 12,
      opacity: 0,
      duration: 0.55,
      stagger: 0.12,
      delay: 0.35,
      ease: "power2.out",
      scrollTrigger: { trigger: ".pipeline", start: "top 92%" },
    });
  }
  $("#dataset-stats").innerHTML = [
    stat("Eligible NOAA samples", dataset.samples.toLocaleString()),
    stat("Four trained classifiers", "4"),
    stat("Date coverage", "1957–2026"),
  ].join("");

  $("#data-funnel").innerHTML = [
    ["NOAA observation dates", dataset.funnel.unique_observation_dates],
    ["Complete daily readings", dataset.funnel.complete_daily_observations],
    ["Next-day labeled samples", dataset.funnel.eligible_classification_samples],
    ["Used in model partitions", dataset.funnel.experimental_samples],
  ].map(([label, count], index) =>
    `<div class="funnel-stage"><span>0${index + 1}</span><strong>${Number(count).toLocaleString()}</strong><small>${label}</small></div>`
  ).join("");
  $("#funnel-exclusions").innerHTML =
    `<p><strong>${dataset.funnel.excluded_for_incomplete_observations.toLocaleString()}</strong> dates lacked at least one of PRCP, TMAX or TMIN.</p>` +
    `<p><strong>${dataset.funnel.excluded_without_next_day_target.toLocaleString()}</strong> complete dates had no valid next-calendar-day precipitation label.</p>` +
    `<p><strong>${dataset.funnel.purged_at_partition_boundaries}</strong> boundary rows were set aside so next-day labels cannot cross into the following partition.</p>` +
    `<p>The 3,848 experimental samples are split chronologically: 2,694 train, 576 validation and 578 held-out test.</p>`;

  if (window.Chart) {
    const text = document.body.classList.contains("light") ? "#617386" : "#9cabbc";
    const grid = document.body.classList.contains("light") ? "#d6e0e8" : "#26384d";
    renderedCharts.push(new Chart($("#trendChart"), {
      type: "bar",
      data: {
        labels: trends.map((row) => row.year),
        datasets: [{
          label: "Observed precipitation in included samples (mm)",
          data: trends.map((row) => row.precipitation_mm),
          backgroundColor: "#66b7ef",
          borderRadius: 3,
        }],
      },
      options: {
        scales: {
          x: { ticks: { color: text, maxTicksLimit: 12 }, grid: { display: false } },
          y: { ticks: { color: text }, grid: { color: grid } },
        },
        plugins: { legend: { display: false }, tooltip: { callbacks: { label: (context) => `${Number(context.raw).toFixed(1)} mm in included observations; incomplete annual coverage` } } },
      },
    }));

    renderedCharts.push(new Chart($("#classChart"), {
      type: "doughnut",
      data: {
        labels: ["No rain", "Rain"],
        datasets: [{
          data: [dataset.class_distribution.no_rain, dataset.class_distribution.rain],
          backgroundColor: ["#66b7ef", "#42d8c5"],
          borderWidth: 0,
        }],
      },
      options: {
        cutout: "72%",
        plugins: { legend: { position: "bottom", labels: { color: text, usePointStyle: true } } },
      },
    }));

    renderedCharts.push(new Chart($("#seasonChart"), {
      type: "line",
      data: {
        labels: seasonal.map((row) => new Date(2000, row.month - 1).toLocaleString("en", { month: "short" })),
        datasets: [{
          label: "Eligible next-day labels with rain",
          data: seasonal.map((row) => row.rain_rate),
          borderColor: "#42d8c5",
          backgroundColor: "rgba(66,216,197,.12)",
          fill: true,
          tension: 0.25,
          pointRadius: 3,
        }],
      },
      options: {
        scales: {
          x: { ticks: { color: text }, grid: { display: false } },
          y: { min: 0, max: 1, ticks: { color: text, callback: (value) => `${Math.round(value * 100)}%` }, grid: { color: grid } },
        },
        plugins: {
          legend: { display: false },
          tooltip: { callbacks: { label: (context) => {
            const row = seasonal[context.dataIndex];
            return `${(row.rain_rate * 100).toFixed(1)}% · ${row.rain_days} rain labels / ${row.eligible_samples} eligible samples`;
          } } },
        },
      },
    }));
  }

  $("#class-summary").innerHTML =
    `<span>No rain<strong>${dataset.class_distribution.no_rain.toLocaleString()}</strong></span>` +
    `<span>Rain<strong>${dataset.class_distribution.rain.toLocaleString()}</strong></span>`;

  function renderSamples() {
    const filter = $("#outcome-filter").value;
    const rows = testSamples
      .filter((row) => filter === "all" || (filter === "rain" ? row.NEXT_DAY_RAIN === 1 : row.NEXT_DAY_RAIN === 0))
      .slice(-50)
      .reverse();
    $("#sampleRows").innerHTML = rows.map((row) =>
      `<tr><td>${row.date}</td><td>${Number(row.TMAX).toFixed(1)}°C</td><td>${Number(row.TMIN).toFixed(1)}°C</td>` +
      `<td>${Number(row.PRCP).toFixed(1)} mm</td><td>${row.NEXT_DAY_RAIN ? "Rain" : "No rain"}</td></tr>`
    ).join("");
  }
  renderSamples();
  $("#outcome-filter").addEventListener("change", renderSamples);

  const names = ["Decision Tree", "Gaussian Naive Bayes", "Support Vector Machine", "Multi-Layer Perceptron"];
  const modelKeys = ["decision_tree", "gaussian_nb", "svm", "mlp"];
  const modelResults = modelKeys.map((key, index) => ({ name: names[index], result: evaluation.models[key] }));

  if (window.Chart) {
    const text = document.body.classList.contains("light") ? "#617386" : "#9cabbc";
    const grid = document.body.classList.contains("light") ? "#d6e0e8" : "#26384d";
    const metricLabels = {
      val_accuracy: "Accuracy — correct overall",
      val_precision: "Precision — rain predictions correct",
      val_recall: "Recall — actual rain detected",
      val_f1: "F1 — balance of precision and recall",
    };
    const metricColors = ["#66b7ef", "#42d8c5", "#a78bfa", "#fb9d9d"];
    metricChart = new Chart($("#metricChart"), {
      type: "bar",
      data: {
        labels: [],
        datasets: [{ label: metricLabels.val_f1, data: [], backgroundColor: [], borderRadius: 4 }],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: { min: 0, max: 1, ticks: { color: text, callback: (value) => `${Math.round(value * 100)}%` }, grid: { color: grid } },
          y: { ticks: { color: text }, grid: { display: false } },
        },
        plugins: { legend: { display: false }, tooltip: { callbacks: { label: (context) => `${(Number(context.raw) * 100).toFixed(1)}%` } } },
      },
    });
    renderedCharts.push(metricChart);
    function updateMetric(metric) {
      const ranked = [...modelResults].sort((a, b) => b.result[metric] - a.result[metric]);
      metricChart.data.labels = ranked.map((entry) => entry.name);
      metricChart.data.datasets[0].label = metricLabels[metric];
      metricChart.data.datasets[0].data = ranked.map((entry) => entry.result[metric]);
      metricChart.data.datasets[0].backgroundColor = ranked.map((entry) => metricColors[names.indexOf(entry.name)]);
      metricChart.update();
      document.querySelectorAll("[data-metric]").forEach((button) => {
        button.setAttribute("aria-pressed", String(button.dataset.metric === metric));
      });
    }
    document.querySelectorAll("[data-metric]").forEach((button) => {
      button.addEventListener("click", () => updateMetric(button.dataset.metric));
    });
    updateMetric("val_f1");
  }

  $("#modelRows").innerHTML = modelResults.map(({ name, result }) =>
    `<tr><td>${name}</td><td>${result.val_accuracy.toFixed(3)}</td><td>${result.val_recall.toFixed(3)}</td>` +
    `<td>${result.val_precision.toFixed(3)}</td><td>${result.val_f1.toFixed(3)}</td></tr>`
  ).join("");

  $("#baseline-grid").innerHTML = evaluation.baselines.map((baseline) =>
    `<div class="baseline-card"><span>${baseline.model}</span>` +
    `<strong>${baseline.f1 === undefined ? "N/A" : baseline.f1.toFixed(3)} rain F1</strong>` +
    `<small>${baseline.accuracy.toFixed(3)} correct overall</small></div>`
  ).join("");

  const best = evaluation.best_model;
  $("#selected-model").innerHTML =
    `<p class="plain-stat">${best.name}</p>` +
    `<p>The model was selected because it achieved the strongest validation rainfall F1: <strong>${best.validation.val_f1.toFixed(3)}</strong>.</p>` +
    `<p>On the separate test set: ${(best.test.test_accuracy * 100).toFixed(1)}% correct overall, ` +
    `${(best.test.test_recall * 100).toFixed(1)}% of rain found, and ${(best.test.test_precision * 100).toFixed(1)}% rain precision.</p>`;

  $("#confusion-grid").innerHTML = modelResults.map(({ name, result }) => {
    const matrix = result.val_confusion_matrix;
    return `<div class="confusion-card"><strong>${name}</strong><table aria-label="${name} validation confusion matrix">` +
      `<caption>Predicted outcome across columns</caption><thead><tr><th scope="col">Recorded</th><th scope="col">No rain</th><th scope="col">Rain</th></tr></thead><tbody>` +
      `<tr><th scope="row">No rain</th><td class="cm-true">${matrix[0][0]}<small>correct dry</small></td><td class="cm-false">${matrix[0][1]}<small>false alarm</small></td></tr>` +
      `<tr><th scope="row">Rain</th><td class="cm-false">${matrix[1][0]}<small>missed rain</small></td><td class="cm-true">${matrix[1][1]}<small>rain found</small></td></tr>` +
      `</tbody></table></div>`;
  }).join("");

  $("#algorithm-details").innerHTML =
    `<p><strong>Decision Tree:</strong> follows feature questions to separate rain and dry weather.</p>` +
    `<p><strong>Gaussian Naive Bayes:</strong> compares the weather values with learned dry and rain distributions.</p>` +
    `<p><strong>Support Vector Machine:</strong> separates patterns using a flexible boundary in the standardized feature space.</p>` +
    `<p><strong>Neural network:</strong> learns combinations through two hidden layers.</p>`;

  if (window.gsap && !prefersReducedMotion) {
    window.gsap.from(".algorithm-card", {
      y: 18,
      opacity: 0,
      duration: 0.6,
      stagger: 0.08,
      ease: "power2.out",
      scrollTrigger: { trigger: ".algorithm-grid", start: "top 88%" },
    });
    document.querySelectorAll(".algorithm-card").forEach((card) => {
      card.addEventListener("mouseenter", () => {
        if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
        window.gsap.to(card.querySelectorAll("b, i, circle"), {
          scale: 1.08,
          duration: 0.28,
          stagger: 0.025,
          transformOrigin: "center",
        });
      });
      card.addEventListener("mouseleave", () => {
        if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
        window.gsap.to(card.querySelectorAll("b, i, circle"), {
          scale: 1,
          duration: 0.28,
          stagger: 0.025,
        });
      });
    });
  }

  $("#model-select").innerHTML = modelInfo.available.map((name) =>
    `<option${name === "Gaussian Naive Bayes" ? " selected" : ""}>${name}</option>`
  ).join("");

  $("#historical-select").innerHTML =
    '<option value="">Enter my own weather</option>' +
    testSamples.slice(-100).map((row, index) => {
      return `<option value="${row.test_index}">${row.date} — ${row.NEXT_DAY_RAIN ? "Rain" : "No rain"}</option>`;
    }).reverse().join("");

  const experimentSelect = $("#experiment-sample");
  experimentSelect.innerHTML = testSamples.map((row) =>
    `<option value="${row.test_index}">${row.date} — recorded ${row.NEXT_DAY_RAIN ? "rain" : "no rain"}</option>`
  ).join("");
  const firstRainExample = testSamples.find((row) => row.NEXT_DAY_RAIN === 1);
  if (firstRainExample) experimentSelect.value = String(firstRainExample.test_index);

  function renderExplanation(explanation) {
    if (explanation.kind === "decision_path") {
      return `<p>Actual tree path for this observation (${explanation.steps.length} split${explanation.steps.length === 1 ? "" : "s"}):</p><ol>` +
        explanation.steps.map((step) =>
          `<li>${escapeHTML(step.feature)} = ${Number(step.value).toFixed(3)} ${step.branch} ${Number(step.threshold).toFixed(3)}</li>`
        ).join("") + "</ol>";
    }
    if (explanation.kind === "naive_bayes_evidence") {
      return `<p>Actual feature log-evidence (positive values favor rain; negative values favor dry weather).</p><ul>` +
        explanation.features.map((feature) =>
          `<li>${escapeHTML(feature.feature)} <strong>${Number(feature.rain_vs_dry_log_evidence).toFixed(3)}</strong></li>`
        ).join("") + "</ul>";
    }
    if (explanation.kind === "svm_margin") {
      return `<p>Actual signed SVM decision margin: <strong>${Number(explanation.margin).toFixed(4)}</strong>. ${escapeHTML(explanation.meaning)}</p>`;
    }
    if (explanation.kind === "mlp_activations") {
      return `<p>Actual network architecture: ${explanation.architecture.join(" → ")}. Mean hidden-layer activations: ` +
        `${explanation.hidden_layer_mean_activations.map((value) => Number(value).toFixed(3)).join(", ")}. ` +
        `${escapeHTML(explanation.meaning)}</p>`;
    }
    return "<p>No model-specific explanation is available.</p>";
  }

  async function runExperiment(index) {
    const button = $("#run-experiment");
    const output = $("#experiment-result");
    button.disabled = true;
    button.textContent = "Running saved classifiers…";
    output.innerHTML = '<p role="status">Evaluating one held-out observation with each trained model.</p>';
    try {
      const response = await fetch("/api/experiment", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ test_index: Number(index) }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
      output.innerHTML =
        `<p class="experiment-date">${escapeHTML(data.date)} · Recorded NOAA outcome: <strong>${escapeHTML(data.recorded_label)}</strong></p>` +
        `<div class="experiment-models">${data.models.map((model) =>
          `<article class="experiment-model"><span>${escapeHTML(model.model)}</span><strong class="${model.prediction === data.recorded_outcome ? "match" : "mismatch"}">${escapeHTML(model.label)}</strong>` +
          `<small>${model.prediction === data.recorded_outcome ? "Matches recorded outcome" : "Differs from recorded outcome"}</small>` +
          `<details><summary>How this model reached its result</summary>${renderExplanation(model.explanation)}</details></article>`
        ).join("")}</div><p class="chart-note">${escapeHTML(data.context)}</p>`;
    } catch (error) {
      output.innerHTML = `<p class="error-message" role="alert">Comparison unavailable: ${escapeHTML(error.message)}</p>`;
    } finally {
      button.disabled = false;
      button.textContent = "Run four-model comparison";
    }
  }
  $("#run-experiment").addEventListener("click", () => runExperiment(experimentSelect.value));
  experimentSelect.addEventListener("change", () => runExperiment(experimentSelect.value));

  const dateInput = $("#observation-date");
  const today = new Date();
  dateInput.value = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
  dateInput.addEventListener("change", () => {
    const encoding = seasonalEncoding(dateInput.value);
    $("#observation-date").dataset.sin = encoding.sin;
    $("#observation-date").dataset.cos = encoding.cos;
  });
  const initialSeason = seasonalEncoding(dateInput.value);
  dateInput.dataset.sin = initialSeason.sin;
  dateInput.dataset.cos = initialSeason.cos;

  $("#historical-select").addEventListener("change", (event) => {
    if (event.target.value === "") return;
    const sample = testSamples.find((row) => row.test_index === Number(event.target.value));
    if (!sample) return;
    $("#observation-date").value = sample.date;
    $("#TMAX").value = Number(sample.TMAX).toFixed(1);
    $("#TMIN").value = Number(sample.TMIN).toFixed(1);
    $("#PRCP").value = Number(sample.PRCP).toFixed(1);
    const encoding = seasonalEncoding(sample.date);
    $("#observation-date").dataset.sin = encoding.sin;
    $("#observation-date").dataset.cos = encoding.cos;
  });

  $("#advanced-toggle").addEventListener("click", () => {
    const fields = $("#advanced-fields");
    const expanded = fields.hidden;
    fields.hidden = !expanded;
    $("#advanced-toggle").setAttribute("aria-expanded", String(expanded));
  });

  $("#prediction-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const submitButton = event.currentTarget.querySelector('button[type="submit"]');
    submitButton.disabled = true;
    submitButton.innerHTML = '<i data-lucide="loader-circle"></i>Checking weather';
    if (window.lucide) window.lucide.createIcons();

    const payload = {
      model: $("#model-select").value,
      TMAX: Number($("#TMAX").value),
      TMIN: Number($("#TMIN").value),
      TEMP_RANGE: Number($("#TMAX").value) - Number($("#TMIN").value),
      PRCP: Number($("#PRCP").value),
      SEASON_SIN: Number($("#observation-date").dataset.sin || seasonalEncoding($("#observation-date").value).sin),
      SEASON_COS: Number($("#observation-date").dataset.cos || seasonalEncoding($("#observation-date").value).cos),
    };

    const historicalIndex = $("#historical-select").value;
    try {
      const response = historicalIndex !== ""
        ? await fetch("/api/predict-test", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ model: payload.model, test_index: Number(historicalIndex) }),
        })
        : await fetch("/api/predict", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
      const outcomeClass = data.prediction ? "prediction-good" : "prediction-dry";
      const recorded = Object.prototype.hasOwnProperty.call(data, "recorded_outcome")
        ? `<p class="result-date">Recorded NOAA outcome: <strong>${escapeHTML(data.recorded_label)}</strong><br>${escapeHTML(data.date)}</p>`
        : `<p class="result-date">Based on the weather values you entered.</p>`;
      $("#prediction-result").innerHTML =
        `<p class="eyebrow">CLASSIFIER RESULT</p><p class="${outcomeClass}">${escapeHTML(data.label)}</p>` +
        `<p>This model assigns one of two labels. Its score is not a calibrated forecast probability.</p>` +
        recorded +
        `<small>${escapeHTML(data.context)}</small>`;
    } catch (error) {
      $("#prediction-result").innerHTML =
        `<h3>Prediction unavailable</h3><p class="error-message" role="alert">${escapeHTML(error.message)}</p>`;
    } finally {
      submitButton.disabled = false;
      submitButton.innerHTML = '<i data-lucide="sparkles"></i>Make prediction';
      if (window.lucide) window.lucide.createIcons();
    }
  });

  const demoSteps = [
    { title: "Observe real weather", copy: "NOAA GHCN-Daily provides 16,299 distinct Lahore observation dates. This project uses station PK000041640; the dataset DOI, retrieval record and source-file checksum are preserved.", section: "about" },
    { title: "Keep complete, valid days", copy: "Of those dates, 6,244 have precipitation, maximum temperature and minimum temperature. A valid next-calendar-day precipitation label reduces the dataset to 3,850 samples. Missing days are never filled with zero.", section: "explore" },
    { title: "Create a fair experiment", copy: "Six current-day features feed four classifiers: Decision Tree, Gaussian Naive Bayes, RBF Support Vector Machine and a 6 → 64 → 32 → 1 neural network. Two boundary rows are purged; partitions are 2,694 train, 576 validation and 578 test.", section: "research" },
    { title: "Compare evidence", copy: "Validation rainfall F1 selects Gaussian Naive Bayes (0.3913), ahead of persistence (0.3262). The held-out test is separate: accuracy 0.8253, precision 0.2826, recall 0.4262, F1 0.3399. The MLP's 0.8906 validation accuracy but 0.0806 rain recall shows why accuracy alone is misleading.", section: "research" },
    { title: "Run a genuine prediction", copy: "A real held-out NOAA weather example is passed through all four committed models. Each prediction is compared with the recorded outcome; no live weather or fabricated score is used.", section: "research", experiment: true },
  ];
  let demoIndex = 0;
  const demoDialog = $("#teacher-demo");
  function renderDemoStep() {
    const step = demoSteps[demoIndex];
    $("#teacher-demo-step").textContent = `STEP 0${demoIndex + 1} · ${step.section.toUpperCase()}`;
    $("#teacher-demo-title").textContent = step.title;
    $("#teacher-demo-content").innerHTML = `<p>${escapeHTML(step.copy)}</p>`;
    $("#teacher-demo-count").textContent = `${demoIndex + 1} of ${demoSteps.length}`;
    $("#teacher-demo-back").disabled = demoIndex === 0;
    $("#teacher-demo-next").textContent = demoIndex === demoSteps.length - 1 ? "Run real example" : "Next";
  }
  $("#teacher-demo-button").addEventListener("click", () => {
    demoIndex = 0;
    renderDemoStep();
    demoDialog.showModal();
  });
  $("#teacher-demo-close").addEventListener("click", () => demoDialog.close());
  $("#teacher-demo-back").addEventListener("click", () => {
    demoIndex = Math.max(0, demoIndex - 1);
    renderDemoStep();
  });
  $("#teacher-demo-next").addEventListener("click", async () => {
    if (demoIndex < demoSteps.length - 1) {
      demoIndex += 1;
      renderDemoStep();
      return;
    }
    showSection("research");
    demoDialog.close();
    await runExperiment(experimentSelect.value);
    $("#experiment-result").scrollIntoView({
      behavior: prefersReducedMotion ? "auto" : "smooth",
      block: "center",
    });
  });

  if (window.lucide) window.lucide.createIcons();

  if (window.gsap && !prefersReducedMotion) {
    document.querySelectorAll("canvas").forEach((canvas) => {
      window.gsap.from(canvas, {
        opacity: 0,
        scale: 0.985,
        duration: 0.7,
        ease: "power2.out",
        scrollTrigger: { trigger: canvas, start: "top 90%" },
      });
    });
  }
}

init().catch((error) => {
  const notice = document.createElement("p");
  notice.className = "error-message";
  notice.setAttribute("role", "alert");
  notice.textContent = `RainSense could not load its research data: ${error.message}`;
  document.querySelector("main").prepend(notice);
  console.error("RainSense initialization failed", error);
});
