// Connects a browser to a player's host: the browser's version of
// net/direct_client.cpp. Game data goes over WebRTC, not through the service.

const SERVICE_TIME = 12_000;
const ASK_TIME = 3_000;
const THROUGH_PLAYER_TIME = 8_000;
const RELAY_TIME = 15_000;
const GIVE_UP_AFTER = 120_000; // without any connection
const NEVER = Infinity;
const CHANNELS = ["reliable", "unreliable"]; // position = gsf::Channel

export class DirectConnection {
  /** "connecting", "direct", "throughPlayer", "relayed" or "ended" */
  status = "connecting";
  endReason = "";

  #url;
  #events;
  #directTime;
  #service = null;
  #link = null;
  /** What is being tried now: "direct", "askPlayers", "throughPlayer" or "cloudRelay", in this order. */
  #step = "direct";
  #iceServers = [];
  #via = null; // the relaying player's {address, port}
  #relayProblem = "";
  #deadline = NEVER;
  #retryAt = NEVER;
  #retryDelay = 1000;
  #lastConnected = performance.now();

  /**
   * @param {string} url the room's address on the service
   * @param {{connected(): void, disconnected(): void, receive(channel: number, bytes: Uint8Array): void}} events
   */
  constructor(url, events, directTime = 12_000) {
    this.#url = url;
    this.#events = events;
    this.#directTime = directTime;
    this.#openService();
  }

  send(channel, message) {
    const c = this.#link?.channels[channel];
    if (c?.readyState !== "open") return;
    // Position updates are worthless once late, so do not queue them.
    if (channel === 1 && c.bufferedAmount > 0) return;
    c.send(message);
  }

  /** Call regularly, also while connected. */
  update() {
    const now = performance.now();
    if (this.status === "ended") return;
    if (this.status !== "connecting") {
      this.#lastConnected = now;
      return;
    }
    if (now - this.#lastConnected > GIVE_UP_AFTER) {
      return this.end(
        this.#relayProblem
          ? `a direct connection failed (${this.#relayProblem}); ask the host to open a router port`
          : "the host could not be reached",
      );
    }
    if (now >= this.#retryAt) return this.#openService();
    if (now < this.#deadline) return;
    if (!this.#link || this.#step === "cloudRelay") return this.#retry();
    if (this.#step !== "direct") return this.#askForCloudRelay();
    this.#step = "askPlayers";
    this.#deadline = now + ASK_TIME;
    this.#tell({ t: "signal", data: { wantRelay: true } });
  }

  end(reason) {
    if (this.status === "ended") return;
    this.status = "ended";
    this.endReason = reason;
    this.#closeService();
    this.#closeLink();
  }

  /** Closes the link as a network failure would. For testing. */
  breakLink() {
    this.#retry();
  }

  #openService() {
    this.#closeService();
    this.#closeLink();
    this.#retryAt = NEVER;
    this.#deadline = performance.now() + SERVICE_TIME;
    this.#step = "direct";
    this.status = "connecting";
    const socket = new WebSocket(this.#url);
    this.#service = socket;
    socket.onmessage = (e) => {
      if (this.#service === socket) this.#onService(JSON.parse(e.data));
    };
    socket.onclose = () => {
      if (this.#service === socket) this.#retry();
    };
  }

  #onService(m) {
    if (m.t === "welcome") {
      this.#iceServers = m.ice;
      this.#openLink(m.ice);
      this.#deadline = performance.now() + this.#directTime;
    } else if (m.t === "signal" && "relay" in m.data) {
      if (this.#step !== "askPlayers") return;
      if (m.data.relay === null) return this.#askForCloudRelay();
      this.#via = m.data.relay;
      this.#step = "throughPlayer";
      this.#openLink(this.#iceServers);
      this.#deadline = performance.now() + THROUGH_PLAYER_TIME;
    } else if (m.t === "signal") {
      this.#link?.accept(m.data);
    } else if (m.t === "relay" && m.ok) {
      this.#openLink(m.ice);
      this.#deadline = performance.now() + RELAY_TIME;
    } else if (m.t === "relay") {
      this.#relayProblem = m.why ?? "relay is unavailable";
      this.#retry();
    }
  }

  #askForCloudRelay() {
    this.#step = "cloudRelay";
    this.#deadline = performance.now() + RELAY_TIME;
    this.#tell({ t: "relay" });
  }

  #openLink(iceServers) {
    this.#closeLink();
    const connection = new RTCPeerConnection({ iceServers });
    const channels = [
      connection.createDataChannel(CHANNELS[0]),
      connection.createDataChannel(CHANNELS[1], { ordered: false, maxRetransmits: 0 }),
    ];
    const early = []; // candidates that arrive before the answer
    const link = {
      connection,
      channels,
      async accept(data) {
        try {
          if (data.sdp) {
            await connection.setRemoteDescription(data);
            for (const c of early.splice(0)) await connection.addIceCandidate(c);
          } else if (data.candidate) {
            if (connection.remoteDescription) await connection.addIceCandidate(data);
            else early.push(data);
          }
        } catch (e) {
          console.warn("Ignored a connection message:", e); // if it mattered, connecting times out
        }
      },
    };
    this.#link = link;
    const isCurrent = () => this.#link === link;

    const lost = () => {
      // Before it opens, a failed link is handled by the deadline.
      if (isCurrent() && this.status !== "connecting" && this.status !== "ended") this.#retry();
    };
    connection.onicecandidate = ({ candidate }) => {
      if (isCurrent() && candidate?.candidate) {
        this.#tell({ t: "signal", data: { candidate: candidate.candidate, sdpMid: candidate.sdpMid } });
      }
    };
    connection.onconnectionstatechange = () => {
      if (["disconnected", "failed", "closed"].includes(connection.connectionState)) lost();
    };
    channels.forEach((channel, i) => {
      channel.binaryType = "arraybuffer";
      channel.onopen = () => {
        if (isCurrent() && channels.every((c) => c.readyState === "open")) this.#opened(link);
      };
      channel.onclose = lost;
      channel.onmessage = ({ data }) => {
        if (isCurrent()) this.#events.receive(i, new Uint8Array(data));
      };
    });
    connection.setLocalDescription().then(() => {
      if (!isCurrent()) return;
      const { type, sdp } = connection.localDescription;
      this.#tell({ t: "signal", data: { type, sdp } });
    });
  }

  #opened(link) {
    this.status = "direct";
    this.#deadline = NEVER;
    this.#retryDelay = 1000;
    this.#relayProblem = "";
    this.#closeService(); // not needed again unless the link breaks
    this.#events.connected();
    const via = this.#step === "throughPlayer" ? this.#via : null;
    findPath(link.connection, via).then((path) => {
      if (this.#link === link && this.status === "direct") this.status = path;
    });
  }

  #retry() {
    if (this.status === "ended") return;
    this.status = "connecting";
    this.#closeService();
    this.#closeLink();
    this.#events.disconnected();
    this.#deadline = NEVER;
    this.#retryAt = performance.now() + this.#retryDelay;
    this.#retryDelay = Math.min(this.#retryDelay * 2, 20_000);
  }

  #tell(message) {
    if (this.#service?.readyState === WebSocket.OPEN) this.#service.send(JSON.stringify(message));
  }
  #closeService() {
    const socket = this.#service;
    this.#service = null;
    socket?.close();
  }
  #closeLink() {
    const link = this.#link;
    this.#link = null;
    link?.connection.close();
  }
}

async function findPath(connection, via) {
  const stats = await connection.getStats();
  for (const s of stats.values()) {
    if (s.type !== "transport" || !s.selectedCandidatePairId) continue;
    const pair = stats.get(s.selectedCandidatePairId);
    const local = stats.get(pair?.localCandidateId), remote = stats.get(pair?.remoteCandidateId);
    if (local?.candidateType === "relay" || remote?.candidateType === "relay") return "relayed";
    if (via && remote?.address === via.address && remote.port === via.port) return "throughPlayer";
  }
  return "direct";
}
