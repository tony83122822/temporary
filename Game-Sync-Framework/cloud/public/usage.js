const $ = (id) => document.getElementById(id);
const STATES = { on: "Relay is on", off: "Relay is off", stopped: "Relay is stopped" };

function show(s) {
  $("state").textContent = STATES[s.state];
  const key = s.state !== "stopped" ? "" : s.keyDeleted ? ". All keys are deleted." : ". Some keys are NOT deleted yet: delete them in the Cloudflare dashboard.";
  $("why").textContent = s.why + key;
  $("month").textContent = `${s.monthGB.toFixed(2)} of ${s.monthLimitGB} GB`;
  $("today").textContent = `${s.todayGB.toFixed(2)} of ${s.dayLimitGB} GB`;
  $("active").textContent = s.active;
  $("checked").textContent = s.checkedAt ? new Date(s.checkedAt).toLocaleString() : "never";
}

async function load() {
  try {
    const response = await fetch("/relay");
    if (!response.ok) throw new Error(`status ${response.status}`);
    show(await response.json());
  } catch {
    $("state").textContent = "The service did not answer";
  }
}

$("refresh").onclick = load;
$("stop").onsubmit = async (event) => {
  event.preventDefault();
  $("note").textContent = "Stopping…";
  try {
    const response = await fetch("/relay/stop", { method: "POST", body: JSON.stringify({ code: $("code").value }) });
    const body = await response.json();
    $("note").textContent = response.ok ? "Stopped" : body.error;
    if (response.ok) show(body);
  } catch {
    $("note").textContent = "The service did not answer. Delete the key in the Cloudflare dashboard.";
  }
};
load();
