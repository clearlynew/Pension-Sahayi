// Asked once: the side panel cannot show Chrome's microphone question itself, so this page asks for the extension.
navigator.mediaDevices.getUserMedia({ audio: true })
  .then(s => { s.getTracks().forEach(t => t.stop()); document.getElementById("ok").hidden = false; chrome.runtime.sendMessage({ type: "micAllowed" }).catch(() => {}); })
  .catch(() => { document.getElementById("no").hidden = false; });
