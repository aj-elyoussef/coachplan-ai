const form = document.getElementById("plan-form");
const statusLine = document.getElementById("status");
const result = document.getElementById("result");
const planBox = document.getElementById("plan");
const submit = form.querySelector("button");
const SECTIONS = { warm_up: "Warm-up", main: "Main session", cool_down: "Cool-down" };
const LISTS = { coaching_cues: "Coaching cues", safety_notes: "Safety notes" };
let planText = "";

// textContent (never innerHTML) means model output cannot inject HTML or scripts.
function add(parent, tag, text, className) {
  const element = document.createElement(tag);
  element.textContent = text;
  if (className) element.className = className;
  parent.appendChild(element);
  return element;
}

function render({ plan, warnings }) {
  planBox.replaceChildren();
  const lines = [plan.title];
  add(planBox, "h2", plan.title);
  warnings.forEach((w) => {
    add(planBox, "p", w, "warning");
    lines.push("WARNING: " + w);
  });
  for (const [key, heading] of Object.entries(SECTIONS)) {
    add(planBox, "h3", heading);
    lines.push("", heading.toUpperCase());
    for (const block of plan[key]) {
      const box = add(planBox, "div", "", "block");
      const title = `${block.name} (${block.minutes} min)`;
      add(box, "h4", title);
      add(box, "p", block.instructions);
      lines.push(`- ${title}: ${block.instructions}`);
    }
  }
  for (const [key, heading] of Object.entries(LISTS)) {
    add(planBox, "h3", heading);
    lines.push("", heading.toUpperCase());
    const list = add(planBox, "ul", "");
    plan[key].forEach((item) => {
      add(list, "li", item);
      lines.push("- " + item);
    });
  }
  planText = lines.join("\n");
  result.hidden = false;
}

function showStatus(message, isError = false) {
  statusLine.textContent = message;
  statusLine.className = isError ? "error" : "";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form));
  data.duration = Number(data.duration);
  submit.disabled = true;
  result.hidden = true;
  showStatus("Building your plan…");
  try {
    const response = await fetch("/api/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    const body = await response.json();
    if (!response.ok) throw new Error(body.error || "Request failed.");
    render(body);
    showStatus(body.mode === "demo" ? "Sample plan (not AI generated)." : "Draft ready. Review before use.");
  } catch (error) {
    // SyntaxError: non-JSON reply. TypeError: network failure.
    const generic = error instanceof SyntaxError || error instanceof TypeError;
    showStatus(generic ? "Could not get a response from the server." : error.message, true);
  } finally {
    submit.disabled = false;
  }
});

document.getElementById("copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(planText);
    showStatus("Copied to clipboard.");
  } catch {
    showStatus("Copy failed. Select the text and copy it manually.", true);
  }
});
document.getElementById("print").addEventListener("click", () => window.print());
