const form = document.getElementById("analyzeForm");
const statusText = document.getElementById("statusText");
const analyzeBtn = document.getElementById("analyzeBtn");
const sampleBtn = document.getElementById("sampleBtn");
const clearBtn = document.getElementById("clearBtn");
const newsText = document.getElementById("newsText");
const newsUrl = document.getElementById("newsUrl");
const predictionPill = document.getElementById("predictionPill");
const confidenceValue = document.getElementById("confidenceValue");
const confidenceFill = document.getElementById("confidenceFill");
const toggles = document.querySelectorAll(".toggle");
const factForm = document.getElementById("factForm");
const claimInput = document.getElementById("claimInput");
const factBtn = document.getElementById("factBtn");
const factStatus = document.getElementById("factStatus");
const factLabel = document.getElementById("factLabel");
const factConfidence = document.getElementById("factConfidence");
const factFill = document.getElementById("factFill");
const factEvidence = document.getElementById("factEvidence");

const sampleCopy =
  "Researchers at the Coastal Data Lab say a new satellite analysis shows coral cover rose 18% in a single year, a historic record. The report claims this rise happened despite a record heat wave, and calls it proof that reef systems can thrive without conservation funding. The team has not published the data yet, but says the findings will change policy discussions worldwide.";

let mode = "fast";

function setStatus(text, tone = "muted") {
  statusText.textContent = text;
  statusText.dataset.tone = tone;
}

function setPrediction(label, confidence) {
  predictionPill.textContent = label;
  const percent = Math.round(confidence * 100);
  confidenceValue.textContent = `${percent}%`;
  confidenceFill.style.width = `${percent}%`;

  if (label === "fake") {
    predictionPill.style.background = "rgba(240, 114, 90, 0.2)";
    predictionPill.style.color = "#f0725a";
  } else {
    predictionPill.style.background = "rgba(94, 211, 179, 0.2)";
    predictionPill.style.color = "#5ed3b3";
  }
}

function setFactStatus(text, tone = "muted") {
  factStatus.textContent = text;
  factStatus.dataset.tone = tone;
}

function setFactResult(label, confidence) {
  factLabel.textContent = label;
  const percent = Math.round(confidence * 100);
  factConfidence.textContent = `${percent}%`;
  factFill.style.width = `${percent}%`;

  if (label === "Refuted") {
    factLabel.style.background = "rgba(240, 114, 90, 0.2)";
    factLabel.style.color = "#f0725a";
  } else if (label === "Supported") {
    factLabel.style.background = "rgba(94, 211, 179, 0.2)";
    factLabel.style.color = "#5ed3b3";
  } else {
    factLabel.style.background = "rgba(255, 255, 255, 0.08)";
    factLabel.style.color = "#b5c2bc";
  }
}

function setEvidence(items) {
  factEvidence.innerHTML = "";
  if (!items || items.length === 0) {
    const li = document.createElement("li");
    li.textContent = "No reliable evidence found yet.";
    factEvidence.appendChild(li);
    return;
  }

  items.forEach((item) => {
    const li = document.createElement("li");
    const title = document.createElement("strong");
    title.textContent = `${item.title}: `;
    const snippet = document.createElement("span");
    snippet.textContent = item.snippet;
    li.appendChild(title);
    li.appendChild(snippet);
    factEvidence.appendChild(li);
  });
}

toggles.forEach((toggle) => {
  toggle.addEventListener("click", () => {
    toggles.forEach((btn) => btn.classList.remove("active"));
    toggle.classList.add("active");
    mode = toggle.dataset.mode || "fast";
  });
});

sampleBtn.addEventListener("click", () => {
  newsText.value = sampleCopy;
  newsUrl.value = "";
});

clearBtn.addEventListener("click", () => {
  newsText.value = "";
  newsUrl.value = "";
  setStatus("Ready");
  predictionPill.textContent = "-";
  confidenceValue.textContent = "--%";
  confidenceFill.style.width = "0%";
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const text = newsText.value.trim();
  const url = newsUrl.value.trim();

  if (!text && !url) {
    setStatus("Add text or a URL to analyze.", "error");
    return;
  }

  setStatus(mode === "deep" ? "Deep scan in progress..." : "Analyzing...");
  analyzeBtn.disabled = true;
  analyzeBtn.textContent = "Working...";

  try {
    const response = await fetch("/predict/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, url }),
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Prediction failed.");
    }

    setPrediction(data.prediction, data.confidence);
    setStatus("Analysis complete.");
  } catch (error) {
    setStatus(error.message, "error");
  } finally {
    analyzeBtn.disabled = false;
    analyzeBtn.textContent = "Analyze";
  }
});

async function handleFactCheck(event) {
  event.preventDefault();
  if (factForm && factForm.reportValidity && !factForm.reportValidity()) {
    return;
  }
  const claim = claimInput.value.trim();
  if (!claim) {
    setFactStatus("Add a statement to check.", "error");
    return;
  }

  setFactStatus("Checking sources...");
  factBtn.disabled = true;
  factBtn.textContent = "Working...";

  try {
    const response = await fetch("/fact-check/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ claim }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Fact check failed.");
    }

    setFactResult(data.label, data.confidence);
    setEvidence(data.evidence);
    setFactStatus("Fact check complete.");
  } catch (error) {
    setFactStatus(error.message, "error");
  } finally {
    factBtn.disabled = false;
    factBtn.textContent = "Check statement";
  }
}

factForm.addEventListener("submit", handleFactCheck);
