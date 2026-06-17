import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, runResearchStream } from "../services/api";

afterEach(() => {
  vi.restoreAllMocks();
});

function streamFromText(text: string): ReadableStream<Uint8Array> {
  return new ReadableStream({
    start(controller) {
      controller.enqueue(new TextEncoder().encode(text));
      controller.close();
    }
  });
}

describe("runResearchStream", () => {
  it("emits parsed events until done", async () => {
    const events: unknown[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          streamFromText(
            'data: {"type":"status","message":"ok"}\n\n' +
              'data: {"type":"done"}\n\n'
          ),
          { status: 200 }
        )
      )
    );

    await runResearchStream({ topic: "AI" }, (event) => events.push(event));

    expect(events).toEqual([
      { type: "status", message: "ok" },
      { type: "done" }
    ]);
  });

  it("throws ApiError for non-2xx responses", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response("bad request", { status: 400 }))
    );

    await expect(runResearchStream({ topic: "AI" }, vi.fn())).rejects.toEqual(
      expect.objectContaining({
        name: "ApiError",
        status: 400
      })
    );
  });

  it("normalizes network failures", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));

    await expect(runResearchStream({ topic: "AI" }, vi.fn())).rejects.toBeInstanceOf(
      ApiError
    );
  });
});
