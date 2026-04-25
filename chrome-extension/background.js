chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === "askQuestion") {
    fetch(`${request.apiBase}/api/ask`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        youtube_url: request.youtubeUrl,
        question: request.question
      })
    })
    .then(r => r.json().then(data => ({ ok: r.ok, data })))
    .then(result => {
      sendResponse({ success: result.ok, data: result.data });
    })
    .catch(error => {
      sendResponse({ success: false, error: error.message });
    });
    
    return true; // Keep the messaging channel open for the async response
  }
});
