const DEFAULT_API_BASE = "http://127.0.0.1:8765";

let currentUrl = location.href;
let root;
let panel;
let launcher;
let statusNode;
let inputNode;
let answerNode;
let metaNode;
let citationsNode;

function isWatchPage() {
  return location.pathname === "/watch" && new URLSearchParams(location.search).has("v");
}

function getVideoElement() {
  return document.querySelector("video");
}

async function getApiBase() {
  const stored = await chrome.storage.sync.get(["ytRagApiBase"]);
  return stored.ytRagApiBase || DEFAULT_API_BASE;
}

function ensureUi() {
  if (root) {
    return;
  }

  root = document.createElement("div");
  root.id = "yt-rag-root";
  root.innerHTML = `
    <button id="yt-rag-launcher" type="button">Ask this video</button>
    <section id="yt-rag-panel" aria-live="polite">
      <div class="yt-rag-header">
        <div>
          <div class="yt-rag-title">YouTube RAG Assistant</div>
          <div class="yt-rag-subtitle">Grounded answers from the current transcript</div>
        </div>
        <button class="yt-rag-close" type="button" aria-label="Close">x</button>
      </div>
      <div class="yt-rag-body">
        <div class="yt-rag-status">Waiting for a playing YouTube video.</div>
        <textarea class="yt-rag-input" placeholder="Ask something about what this video says..."></textarea>
        <div class="yt-rag-actions">
          <button class="yt-rag-submit" type="button">Ask</button>
          <button class="yt-rag-refresh" type="button">Refresh video</button>
        </div>
        <div class="yt-rag-answer">Your answer will appear here.</div>
        <div class="yt-rag-meta"></div>
        <div class="yt-rag-citations"></div>
      </div>
    </section>
  `;

  document.body.appendChild(root);

  launcher = root.querySelector("#yt-rag-launcher");
  panel = root.querySelector("#yt-rag-panel");
  statusNode = root.querySelector(".yt-rag-status");
  inputNode = root.querySelector(".yt-rag-input");
  answerNode = root.querySelector(".yt-rag-answer");
  metaNode = root.querySelector(".yt-rag-meta");
  citationsNode = root.querySelector(".yt-rag-citations");

  launcher.addEventListener("click", () => panel.classList.toggle("yt-rag-open"));
  root.querySelector(".yt-rag-close").addEventListener("click", () => panel.classList.remove("yt-rag-open"));
  root.querySelector(".yt-rag-submit").addEventListener("click", askQuestion);
  root.querySelector(".yt-rag-refresh").addEventListener("click", updateForCurrentVideo);
}

function setStatus(message) {
  if (statusNode) {
    statusNode.textContent = message;
  }
}

function setAnswer(message) {
  if (answerNode) {
    answerNode.textContent = message;
  }
}

function renderCitations(citations) {
  citationsNode.innerHTML = "";
  for (const citation of citations || []) {
    const chip = document.createElement("span");
    chip.className = "yt-rag-chip";
    chip.textContent = citation;
    citationsNode.appendChild(chip);
  }
}

function renderMeta(result) {
  metaNode.innerHTML = `
    <div><strong>Language:</strong> ${result.transcript_language_name} (${result.transcript_language_code})</div>
    <div><strong>Translated:</strong> ${String(result.translated_to_english)}</div>
    <div><strong>Cached index:</strong> ${String(result.used_cached_index)}</div>
  `;
}

async function askQuestion() {
  const question = inputNode.value.trim();
  if (!question) {
    setStatus("Enter a question first.");
    return;
  }

  if (!isWatchPage()) {
    setStatus("Open a YouTube watch page first.");
    return;
  }

  const apiBase = await getApiBase();
  setStatus("Thinking through the current video transcript...");
  setAnswer("Loading...");
  renderCitations([]);

  try {
    chrome.runtime.sendMessage({
      action: "askQuestion",
      apiBase: apiBase,
      youtubeUrl: location.href,
      question: question
    }, (response) => {
      if (chrome.runtime.lastError) {
        setStatus("Could not reach the extension background script.");
        setAnswer(`Error: ${chrome.runtime.lastError.message}`);
        return;
      }
      
      if (!response.success) {
        setStatus("Could not reach the local RAG server. Make sure it's running!");
        setAnswer(`Error: ${response.error || (response.data && response.data.error) || "Request failed"}`);
        return;
      }

      const result = response.data;
      setStatus("Answer ready.");
      setAnswer(result.answer || "No answer returned.");
      renderMeta(result);
      renderCitations(result.citations || []);
      panel.classList.add("yt-rag-open");
    });
  } catch (error) {
    setStatus("Error communicating with extension.");
    setAnswer(`Error: ${error.message}`);
  }
}

function bindVideoEvents() {
  const video = getVideoElement();
  if (!video || video.dataset.ytRagBound === "true") {
    return;
  }

  video.dataset.ytRagBound = "true";
  video.addEventListener("play", () => {
    ensureUi();
    launcher.style.display = "inline-flex";
    setStatus("Video playing. Ask a grounded question about this transcript.");
  });
}

function updateForCurrentVideo() {
  ensureUi();
  currentUrl = location.href;
  if (!isWatchPage()) {
    launcher.style.display = "none";
    panel.classList.remove("yt-rag-open");
    setStatus("Navigate to a YouTube video page to use the assistant.");
    return;
  }

  launcher.style.display = "inline-flex";
  setStatus("Ready for the current video.");
  setAnswer("Your answer will appear here.");
  metaNode.innerHTML = "";
  renderCitations([]);
  bindVideoEvents();
}

function watchNavigation() {
  const observer = new MutationObserver(() => {
    if (location.href !== currentUrl) {
      currentUrl = location.href;
      updateForCurrentVideo();
    }
    bindVideoEvents();
  });

  observer.observe(document.documentElement, {
    childList: true,
    subtree: true
  });
}

ensureUi();
updateForCurrentVideo();
watchNavigation();
