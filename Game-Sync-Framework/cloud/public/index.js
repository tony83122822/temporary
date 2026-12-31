import { setPlayerName } from "./player.js";

const $ = (id) => document.getElementById(id);

$("name").value = localStorage.getItem("name") ?? "";
$("name").oninput = () => setPlayerName($("name").value);

async function showRooms() {
  const note = $("rooms-note");
  try {
    const response = await fetch("/rooms?game=factory");
    if (!response.ok) throw new Error(`status ${response.status}`);
    const { rooms } = await response.json();
    $("rooms").replaceChildren(
      ...rooms.map((room) => {
        const item = document.createElement("li");
        item.className = "row";
        const label = document.createElement("span");
        label.className = "grow";
        label.textContent = `${room.name} (${room.players} of ${room.maxPlayers} players)`;
        const join = document.createElement("button");
        join.textContent = "Join";
        join.disabled = room.players >= room.maxPlayers;
        join.onclick = () => (location.href = `factory.html?room=${room.id}`);
        item.append(label, join);
        return item;
      }),
    );
    note.textContent = rooms.length === 0 ? "No open rooms." : "";
  } catch (e) {
    note.textContent = `The room list could not be loaded (${e.message}).`;
  }
}
$("refresh").onclick = showRooms;
showRooms();

$("create").onclick = async () => {
  $("create").disabled = true;
  try {
    const response = await fetch("/matches", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ seats: Number($("seats").value) }),
    });
    if (!response.ok) throw new Error(`status ${response.status}`);
    location.href = `cards.html?match=${(await response.json()).match}`;
  } catch (e) {
    $("create-note").textContent = `The match could not be created (${e.message}).`;
    $("create").disabled = false;
  }
};
