const DEFAULT_API_BASE = "http://127.0.0.1:8765";

async function loadSettings() {
  const result = await chrome.storage.sync.get(["ytRagApiBase"]);
  document.getElementById("apiBase").value = result.ytRagApiBase || DEFAULT_API_BASE;
}

async function saveSettings() {
  const value = document.getElementById("apiBase").value.trim() || DEFAULT_API_BASE;
  await chrome.storage.sync.set({ ytRagApiBase: value });
  document.getElementById("status").textContent = "Saved.";
}

document.getElementById("saveButton").addEventListener("click", saveSettings);
loadSettings();
