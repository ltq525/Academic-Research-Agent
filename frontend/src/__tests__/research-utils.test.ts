import { describe, expect, it } from "vitest";

import {
  extractOptionalString,
  findTask,
  formatToolResult,
  parseSources
} from "../utils/research";
import type { TodoTaskView } from "../types/research";

describe("research utils", () => {
  it("parses bullet style sources", () => {
    const sources = parseSources(
      "* Example title : https://example.com\nMost relevant content from source: useful snippet"
    );

    expect(sources).toHaveLength(1);
    expect(sources[0]).toMatchObject({
      title: "Example title",
      url: "https://example.com",
      snippet: "useful snippet"
    });
  });

  it("parses labelled sources", () => {
    const sources = parseSources(
      "Source: Research note\nURL: https://example.org\n信息内容: 中文摘要"
    );

    expect(sources[0]?.title).toBe("Research note");
    expect(sources[0]?.url).toBe("https://example.org");
    expect(sources[0]?.snippet).toBe("中文摘要");
  });

  it("truncates long tool results", () => {
    const result = formatToolResult("x".repeat(950));

    expect(result).toHaveLength(903);
    expect(result.endsWith("...")).toBe(true);
  });

  it("extracts optional strings safely", () => {
    expect(extractOptionalString("  note-1 ")).toBe("note-1");
    expect(extractOptionalString("   ")).toBeNull();
    expect(extractOptionalString(null)).toBeNull();
  });

  it("finds tasks from numeric or string ids", () => {
    const tasks = [{ id: 2, title: "Task" }] as TodoTaskView[];

    expect(findTask(tasks, "2")?.title).toBe("Task");
    expect(findTask(tasks, 2)?.title).toBe("Task");
    expect(findTask(tasks, "bad")).toBeUndefined();
  });
});
