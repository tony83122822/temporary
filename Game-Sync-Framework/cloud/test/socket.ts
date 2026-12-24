import { SELF } from "cloudflare:test";

export type Message = Record<string, any>;

/** A test client that hands out received messages in order. */
export class Socket {
  readonly received: Message[] = [];
  closed: { code: number; reason: string } | null = null;
  private wake: (() => void)[] = [];

  private constructor(private readonly ws: WebSocket) {
    ws.accept();
    ws.addEventListener("message", (e) => {
      this.received.push(JSON.parse(e.data as string));
      this.notify();
    });
    ws.addEventListener("close", (e) => {
      this.closed = { code: e.code, reason: e.reason };
      this.notify();
    });
  }

  static async open(path: string): Promise<Socket> {
    const response = await SELF.fetch(`https://test${path}`, { headers: { Upgrade: "websocket" } });
    if (!response.webSocket) throw new Error(`refused: ${response.status} ${await response.text()}`);
    return new Socket(response.webSocket);
  }

  send(message: object): void {
    this.ws.send(JSON.stringify(message));
  }
  sendRaw(message: string): void {
    this.ws.send(message);
  }
  close(): void {
    this.ws.close(1000, "bye");
  }

  /** Removes and returns the next message of this type, waiting up to two seconds. */
  async next(type: string): Promise<Message> {
    return this.until(() => {
      const i = this.received.findIndex((m) => m.t === type);
      return i < 0 ? undefined : this.received.splice(i, 1)[0];
    }, type);
  }
  async untilClosed(): Promise<{ code: number; reason: string }> {
    return this.until(() => this.closed ?? undefined, "close");
  }

  private async until<T>(poll: () => T | undefined, what: string): Promise<T> {
    const deadline = Date.now() + 2000;
    for (;;) {
      const value = poll();
      if (value !== undefined) return value;
      if (Date.now() > deadline) throw new Error(`no "${what}"; have ${JSON.stringify(this.received)}`);
      await new Promise<void>((resolve) => {
        this.wake.push(resolve);
        setTimeout(resolve, 100);
      });
    }
  }
  private notify(): void {
    for (const resolve of this.wake.splice(0)) resolve();
  }
}

export async function post(path: string, body: object): Promise<Message> {
  const response = await SELF.fetch(`https://test${path}`, { method: "POST", body: JSON.stringify(body) });
  return { status: response.status, ...(await response.json<Message>()) };
}
