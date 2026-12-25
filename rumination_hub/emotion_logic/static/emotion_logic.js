const $ = (id) => document.getElementById(id);
let context = "";
let historyKey = localStorage.getItem("aneira_emotion_logic_history_key");
if (!historyKey) {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  historyKey = Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
  localStorage.setItem("aneira_emotion_logic_history_key", historyKey);
}
const headers = { "Content-Type": "application/json", "X-History-Key": historyKey };

function showResult(result) {
  for (const part of ["attachment_pull", "cognitive_trap", "objective_reality", "logic_anchor"]) {
    $(part).textContent = result[part] || "";
    $(part).parentElement.hidden = !result[part];
  }
  $("el-reply").textContent = result.conversational_reply;
}

async function loadHistory() {
  const response = await fetch("/rumination-hub/emotion-logic/api/history", { headers });
  if (!response.ok) throw new Error("Unable to load history");
  const data = await response.json();
  const list = $("el-history");
  list.replaceChildren();
  const historySection = $("el-history-section");
  if (historySection) historySection.hidden = data.turns.length === 0;
  for (const turn of data.turns) {
    const item = document.createElement("li");
    const content = document.createElement("p");
    content.textContent = `${turn.created_at} — ${turn.message}`;
    const reply = document.createElement("p");
    reply.textContent = turn.result.conversational_reply || "";
    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "Delete";
    remove.addEventListener("click", async () => {
      try {
        const deleted = await fetch(`/rumination-hub/emotion-logic/api/history/${turn.id}`, { method: "DELETE", headers });
        if (!deleted.ok) throw new Error("Unable to delete");
        await loadHistory();
      } catch (_) {
        $("el-status").textContent = "Unable to delete this entry.";
      }
    });
    item.append(content, reply, remove);
    list.append(item);
  }
}

$("el-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = $("el-message").value.trim();
  if (!message) return;
  const button = $("el-submit");
  button.disabled = true;
  $("el-status").textContent = "Thinking…";
  try {
    const response = await fetch("/rumination-hub/emotion-logic/api/analyze", {
      method: "POST", headers, body: JSON.stringify({ message, context }),
    });
    if (!response.ok) throw new Error("Unable to analyze");
    const result = await response.json();
    showResult(result);
    context = result.context_sufficient ? "" : [context, message].filter(Boolean).join(" ");
    $("el-message").value = "";
    $("el-status").textContent = result.context_sufficient ? "Reflection ready." : "A little more context would help.";
    await loadHistory();
    const panel=$("el-reply").closest(".emotion-writing");
    if(panel) panel.scrollTop += $("el-reply").getBoundingClientRect().top - panel.getBoundingClientRect().top;
  } catch (_) {
    $("el-status").textContent = "Unable to complete the request. Please try again.";
  } finally {
    button.disabled = false;
  }
});

loadHistory().catch(() => { $("el-status").textContent = "Unable to load history."; });
