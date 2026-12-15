const $ = (selector) => document.querySelector(selector);
const sectionNames = {
  overview: "Overview",
  predict: "Predict",
  explore: "Explore",
  research: "Research",
  about: "About",
};
let testSamples = [];

function showSection(section) {
  document.querySelectorAll(".nav-link,.page-section").forEach((element) => element.classList.remove("active"));
  const button = document.querySelector(`.nav-link[data-section="${section}"]`);
  const page = document.getElementById(section);
  if (!button || !page) return;
  button.classList.add("active");
  page.classList.add("active");
  $("#page-title").textContent = sectionNames[section];
  window.scrollTo({ top: 0, behavior: "smooth" });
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
  const date = dateValue ? new Date(`${dateValue}T12:00:00`) : new Date();
  const start = new Date(date.getFullYear(), 0, 0);
  const day = Math.floor((date - start) / 86400000);
  const angle = (2 * Math.PI * day) / 365.25;
  return { sin: Math.sin(angle).toFixed(4), cos: Math.cos(angle).toFixed(4) };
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
  const [dataset, evaluation, trends, testRows, modelInfo] = await Promise.all([
    fetch("/api/dataset").then((response) => response.json()),
    fetch("/api/evaluation").then((response) => response.json()),
    fetch("/api/annual-trends").then((response) => response.json()),
    fetch("/api/test-samples?limit=578").then((response) => response.json()),
    fetch("/api/models").then((response) => response.json()),
  ]);

  testSamples = testRows;
  startAtmosphere();
  if (window.gsap) {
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
    stat("Verified observations", dataset.samples.toLocaleString()),
    stat("Four trained classifiers", "4"),
    stat("Date coverage", "1957–2026"),
  ].join("");

  if (window.Chart) {
    const text = document.body.classList.contains("light") ? "#617386" : "#9cabbc";
    const grid = document.body.classList.contains("light") ? "#d6e0e8" : "#26384d";
    new Chart($("#trendChart"), {
      type: "bar",
      data: {
        labels: trends.map((row) => row.year),
        datasets: [{
          label: "Recorded rainfall (mm)",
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
        plugins: { legend: { display: false }, tooltip: { callbacks: { label: (context) => `${Number(context.raw).toFixed(1)} mm` } } },
      },
    });

    new Chart($("#classChart"), {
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
    });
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
    new Chart($("#metricChart"), {
      type: "radar",
      data: {
        labels: ["Correct overall", "Rain found", "Rain precision", "Rain F1"],
        datasets: modelResults.map(({ name, result }, index) => ({
          label: name,
          data: [result.val_accuracy, result.val_precision, result.val_recall, result.val_f1],
          borderColor: ["#66b7ef", "#42d8c5", "#a78bfa", "#fb9d9d"][index],
          backgroundColor: ["rgba(102,183,239,.09)", "rgba(66,216,197,.09)", "rgba(167,139,250,.09)", "rgba(251,157,157,.09)"][index],
          pointRadius: 2,
        })),
      },
      options: {
        scales: {
          r: {
            min: 0,
            max: 1,
            ticks: { color: text, backdropColor: "transparent" },
            pointLabels: { color: text, font: { size: 11 } },
            grid: { color: grid },
          },
        },
        plugins: { legend: { position: "bottom", labels: { color: text, usePointStyle: true } } },
      },
    });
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
    return `<div class="confusion-card"><strong>${name}</strong><table><tbody>` +
      `<tr><td>${matrix[0][0]}</td><td>${matrix[0][1]}</td></tr>` +
      `<tr><td>${matrix[1][0]}</td><td>${matrix[1][1]}</td></tr>` +
      `</tbody></table><small>Dry correct / False rain<br>Rain missed / Rain found</small></div>`;
  }).join("");

  $("#algorithm-details").innerHTML =
    `<p><strong>Decision Tree:</strong> follows feature questions to separate rain and dry weather.</p>` +
    `<p><strong>Gaussian Naive Bayes:</strong> compares the weather values with learned dry and rain distributions.</p>` +
    `<p><strong>Support Vector Machine:</strong> separates patterns using a flexible boundary in the standardized feature space.</p>` +
    `<p><strong>Neural network:</strong> learns combinations through two hidden layers.</p>`;

  if (window.gsap) {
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

  const dateInput = $("#observation-date");
  dateInput.value = "2026-06-15";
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
    let response;
    if (historicalIndex !== "") {
      response = await fetch("/api/predict-test", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model: payload.model, test_index: Number(historicalIndex) }),
      });
    } else {
      response = await fetch("/api/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    }

    const data = await response.json();
    submitButton.disabled = false;
    submitButton.innerHTML = '<i data-lucide="sparkles"></i>Make prediction';
    if (window.lucide) window.lucide.createIcons();
    if (!response.ok) {
      $("#prediction-result").innerHTML = `<h3>Prediction unavailable</h3><p>${data.error}</p>`;
      return;
    }

    const outcomeClass = data.prediction ? "prediction-good" : "prediction-dry";
    const recorded = Object.prototype.hasOwnProperty.call(data, "recorded_outcome")
      ? `<p class="result-date">Recorded outcome: <strong>${data.recorded_label}</strong><br>${data.date}</p>`
      : `<p class="result-date">Based on the weather values you entered.</p>`;
    $("#prediction-result").innerHTML =
      `<p class="eyebrow">MODEL RESULT</p><p class="${outcomeClass}">${data.label}</p>` +
      `<p><strong>${(data.rainfall_probability * 100).toFixed(1)}%</strong> model classification score</p>` +
      recorded +
      `<small>${data.context}. It is not a weather forecast.</small>`;
  });

  if (window.lucide) window.lucide.createIcons();

  if (window.gsap) {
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

init();
