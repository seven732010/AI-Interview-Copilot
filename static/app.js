const state = {
  activeCandidateId: null,
};

const byId = (id) => document.getElementById(id);

function setStatus(message, isError = false) {
  const node = byId("globalStatus");
  node.textContent = message;
  node.className = isError ? "status error" : "status";
}

async function api(url, options = {}) {
  const response = await fetch(url, options);
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    throw new Error(payload.detail || payload.message || "请求失败");
  }
  return payload;
}

async function parseFile(file) {
  const formData = new FormData();
  formData.append("file", file);
  return api("/api/parse_upload", {
    method: "POST",
    body: formData,
  });
}

async function loadUpload(inputId, targetId) {
  const input = byId(inputId);
  if (!input.files.length) return;
  const parsed = await parseFile(input.files[0]);
  byId(targetId).value = parsed.text;
}

function renderSimpleList(targetId, items) {
  byId(targetId).innerHTML = items.map((item) => `<li>${item}</li>`).join("");
}

function renderQuestions(items) {
  byId("questionList").innerHTML = items.map((item) => `
    <article class="question-card">
      <p class="chip">${item.category}</p>
      <h4>${item.question}</h4>
      <p>${item.intent}</p>
    </article>
  `).join("");
}

function renderScorecard(items) {
  byId("scorecardList").innerHTML = items.map((item) => `
    <article class="scorecard-card">
      <div class="score-top">
        <h4>${item.dimension}</h4>
        <span>${item.rating}/5</span>
      </div>
      <p><strong>证据：</strong>${item.evidence}</p>
      <p><strong>关注：</strong>${item.concern}</p>
    </article>
  `).join("");
}

function renderEvidence(targetId, items) {
  const node = byId(targetId);
  if (!items || !items.length) {
    node.innerHTML = `<div class="empty-inline">暂无可展示证据</div>`;
    return;
  }
  node.innerHTML = items.map((item) => `
    <article class="evidence-card">
      <div class="evidence-head">
        <span class="chip">${item.source_type}</span>
        <strong>${item.title}</strong>
      </div>
      <p>${item.snippet}</p>
    </article>
  `).join("");
}

function addChatMessage(role, text, evidence = []) {
  const node = document.createElement("article");
  node.className = `chat-message ${role}`;
  const evidenceHtml = evidence.length ? `
    <div class="mini-evidence">
      ${evidence.map((item) => `<p><strong>${item.title}</strong>：${item.snippet}</p>`).join("")}
    </div>
  ` : "";
  node.innerHTML = `
    <p class="eyebrow">${role === "user" ? "Recruiter" : "Copilot"}</p>
    <p>${text}</p>
    ${evidenceHtml}
  `;
  byId("chatMessages").appendChild(node);
  byId("chatMessages").scrollTop = byId("chatMessages").scrollHeight;
}

function renderDossier(candidate) {
  state.activeCandidateId = candidate.candidate_id;
  byId("emptyDossier").classList.add("hidden");
  byId("dossierPanel").classList.remove("hidden");
  byId("fitSummary").textContent = candidate.dossier?.fit_summary || "尚未生成分析包";
  byId("finalRecommendation").textContent = candidate.dossier?.final_recommendation || "尚未生成分析包";
  renderSimpleList("strengthList", candidate.dossier?.top_strengths || []);
  renderSimpleList("riskList", candidate.dossier?.risk_flags || []);
  renderSimpleList("strategyList", candidate.dossier?.interviewer_strategy || []);
  renderQuestions(candidate.dossier?.follow_up_questions || []);
  renderScorecard(candidate.dossier?.scorecard || []);
  renderEvidence("dossierEvidence", candidate.dossier?.evidence || []);
  byId("chatMessages").innerHTML = "";
  addChatMessage("assistant", `已载入 ${candidate.candidate_name} 的候选人资料。你可以继续询问风险点、追问策略、是否值得推进等问题。`);
}

function renderCandidateList(items) {
  const node = byId("candidateList");
  if (!items.length) {
    node.innerHTML = `<div class="empty-inline">还没有候选人档案</div>`;
    return;
  }
  node.innerHTML = items.map((item) => `
    <button class="list-item ${state.activeCandidateId === item.candidate_id ? "active" : ""}" data-id="${item.candidate_id}">
      <strong>${item.candidate_name}</strong>
      <span>${item.role_title}</span>
      <em>${item.dossier_ready ? "分析包已生成" : "仅建档"}</em>
    </button>
  `).join("");
  node.querySelectorAll(".list-item").forEach((button) => {
    button.addEventListener("click", async () => {
      const candidate = await api(`/api/candidates/${button.dataset.id}`);
      renderDossier(candidate);
      await refreshCandidates();
    });
  });
}

function renderKnowledgeList(items) {
  const node = byId("knowledgeList");
  if (!items.length) {
    node.innerHTML = `<div class="empty-inline">招聘知识库还是空的</div>`;
    return;
  }
  node.innerHTML = items.map((item) => `
    <article class="knowledge-item">
      <strong>${item.title}</strong>
      <span>${item.doc_type}</span>
      <em>${item.source_name}</em>
    </article>
  `).join("");
}

async function refreshCandidates() {
  const payload = await api("/api/candidates");
  renderCandidateList(payload.items);
}

async function refreshKnowledge() {
  const payload = await api("/api/knowledge");
  renderKnowledgeList(payload.items);
}

async function createCandidate() {
  try {
    setStatus("正在准备候选人资料...");
    await loadUpload("resumeFile", "resumeText");
    await loadUpload("jdFile", "jdText");
    const payload = {
      candidate_name: byId("candidateName").value.trim(),
      role_title: byId("roleTitle").value.trim(),
      focus_area: byId("focusArea").value.trim() || "综合筛选",
      resume_text: byId("resumeText").value.trim(),
      jd_text: byId("jdText").value.trim(),
      recruiter_notes: byId("recruiterNotes").value.trim(),
      generate_dossier: true,
    };
    const candidate = await api("/api/candidates", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    renderDossier(candidate);
    await refreshCandidates();
    setStatus("候选人分析包已生成。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function addKnowledge() {
  try {
    const payload = {
      title: byId("knowledgeTitle").value.trim(),
      doc_type: byId("knowledgeType").value,
      source_name: byId("knowledgeSource").value.trim() || "manual-entry",
      content: byId("knowledgeContent").value.trim(),
    };
    await api("/api/knowledge", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    byId("knowledgeContent").value = "";
    await refreshKnowledge();
    setStatus("知识库文档已写入。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function searchKnowledge() {
  try {
    const payload = await api("/api/knowledge/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: byId("knowledgeQuery").value.trim(),
        top_k: 4,
      }),
    });
    renderEvidence("knowledgeSearchResults", payload.results);
    setStatus("知识库检索完成。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function regenerateDossier() {
  if (!state.activeCandidateId) return;
  try {
    await api(`/api/candidates/${state.activeCandidateId}/regenerate`, { method: "POST" });
    const candidate = await api(`/api/candidates/${state.activeCandidateId}`);
    renderDossier(candidate);
    await refreshCandidates();
    setStatus("分析包已重新生成。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function askRecruiterQuestion() {
  if (!state.activeCandidateId) {
    setStatus("请先选择或创建候选人。", true);
    return;
  }
  const input = byId("chatInput");
  const message = input.value.trim();
  if (!message) return;
  addChatMessage("user", message);
  input.value = "";
  try {
    const payload = await api("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        candidate_id: state.activeCandidateId,
        message,
      }),
    });
    addChatMessage("assistant", payload.answer, payload.evidence || []);
  } catch (error) {
    addChatMessage("assistant", `请求失败：${error.message}`);
  }
}

byId("createCandidateBtn").addEventListener("click", createCandidate);
byId("addKnowledgeBtn").addEventListener("click", addKnowledge);
byId("searchKnowledgeBtn").addEventListener("click", searchKnowledge);
byId("chatBtn").addEventListener("click", askRecruiterQuestion);
byId("regenerateBtn").addEventListener("click", regenerateDossier);
byId("refreshCandidatesBtn").addEventListener("click", refreshCandidates);
byId("refreshKnowledgeBtn").addEventListener("click", refreshKnowledge);
byId("chatInput").addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    askRecruiterQuestion();
  }
});

Promise.all([refreshCandidates(), refreshKnowledge()])
  .then(() => setStatus("系统就绪。"))
  .catch((error) => setStatus(error.message, true));
