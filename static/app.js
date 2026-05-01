const state = {
  kitId: null,
};

const byId = (id) => document.getElementById(id);

async function parseFile(file) {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch("/api/parse_upload", {
    method: "POST",
    body: formData,
  });
  if (!response.ok) {
    const payload = await response.json();
    throw new Error(payload.detail || "Upload failed");
  }
  return response.json();
}

async function loadUpload(inputId, targetId) {
  const input = byId(inputId);
  if (!input.files.length) return;
  const parsed = await parseFile(input.files[0]);
  byId(targetId).value = parsed.text;
}

function renderList(targetId, items) {
  byId(targetId).innerHTML = items.map((item) => `<li>${item}</li>`).join("");
}

function renderQuestions(items) {
  byId("questionList").innerHTML = items.map((item) => `
    <article class="question-card">
      <p class="chip">${item.category}</p>
      <h3>${item.question}</h3>
      <p>${item.intent}</p>
    </article>
  `).join("");
}

function renderScorecard(items) {
  byId("scorecardList").innerHTML = items.map((item) => `
    <article class="scorecard-card">
      <div class="scorecard-top">
        <h3>${item.dimension}</h3>
        <span>${item.rating}/5</span>
      </div>
      <p><strong>Evidence:</strong> ${item.evidence}</p>
      <p><strong>Concern:</strong> ${item.concern}</p>
    </article>
  `).join("");
}

function setStatus(message, isError = false) {
  const node = byId("statusText");
  node.textContent = message;
  node.className = isError ? "status-text error" : "status-text";
}

function addChatMessage(role, text) {
  const node = document.createElement("div");
  node.className = `chat-message ${role}`;
  node.innerHTML = `<p class="label">${role === "user" ? "Recruiter" : "Copilot"}</p><p>${text}</p>`;
  byId("chatMessages").appendChild(node);
  byId("chatMessages").scrollTop = byId("chatMessages").scrollHeight;
}

async function generateKit() {
  try {
    setStatus("Preparing uploads...");
    await loadUpload("resumeFile", "resumeText");
    await loadUpload("jdFile", "jdText");

    const payload = {
      candidate_name: byId("candidateName").value.trim(),
      role_title: byId("roleTitle").value.trim(),
      focus_area: byId("focusArea").value.trim() || "General screening",
      resume_text: byId("resumeText").value.trim(),
      jd_text: byId("jdText").value.trim(),
    };

    setStatus("Generating recruiter dossier...");
    const response = await fetch("/api/interview_kit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Failed to generate interview kit");
    }

    state.kitId = data.kit_id;
    byId("fitSummary").textContent = data.fit_summary;
    byId("finalRecommendation").textContent = data.final_recommendation;
    renderList("strengthList", data.top_strengths);
    renderList("riskList", data.risk_flags);
    renderList("strategyList", data.interviewer_strategy);
    renderQuestions(data.follow_up_questions);
    renderScorecard(data.scorecard);

    byId("emptyState").classList.add("hidden");
    byId("resultPanel").classList.remove("hidden");
    byId("chatMessages").innerHTML = "";
    addChatMessage("assistant", `Interview kit ready for ${data.candidate_name}. Ask me anything about the candidate or the interview plan.`);
    setStatus("Interview kit generated.");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function askQuestion() {
  const input = byId("chatInput");
  const message = input.value.trim();
  if (!message || !state.kitId) return;

  addChatMessage("user", message);
  input.value = "";

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        kit_id: state.kitId,
        message,
      }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Chat request failed");
    }
    addChatMessage("assistant", data.answer);
  } catch (error) {
    addChatMessage("assistant", `I hit an error: ${error.message}`);
  }
}

byId("generateBtn").addEventListener("click", generateKit);
byId("chatBtn").addEventListener("click", askQuestion);
byId("chatInput").addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    askQuestion();
  }
});
