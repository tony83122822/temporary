/** The name used in every game, remembered by this browser. */
export function playerName() {
  return localStorage.getItem("name")?.trim() || "Player";
}
export function setPlayerName(name) {
  localStorage.setItem("name", name.trim());
}
/** The WebSocket address of a path on this service. */
export function socketUrl(path) {
  return `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}${path}`;
}
