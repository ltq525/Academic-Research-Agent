import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import EmptyState from "../components/common/EmptyState.vue";
import ErrorState from "../components/common/ErrorState.vue";
import MarkdownRenderer from "../components/common/MarkdownRenderer.vue";
import ResearchForm from "../components/research/ResearchForm.vue";
import SummaryBlock from "../components/research/SummaryBlock.vue";
import TaskList from "../components/research/TaskList.vue";
import type { TodoTaskView } from "../types/research";

describe("common states", () => {
  it("renders empty state action", async () => {
    const wrapper = mount(EmptyState, {
      props: {
        title: "暂无数据",
        description: "请稍后重试",
        actionLabel: "刷新"
      }
    });

    await wrapper.get("button").trigger("click");

    expect(wrapper.text()).toContain("暂无数据");
    expect(wrapper.emitted("action")).toHaveLength(1);
  });

  it("renders retryable error state", async () => {
    const wrapper = mount(ErrorState, {
      props: {
        message: "服务不可用",
        retryLabel: "重试"
      }
    });

    await wrapper.get("button").trigger("click");

    expect(wrapper.text()).toContain("服务不可用");
    expect(wrapper.emitted("retry")).toHaveLength(1);
  });

  it("renders markdown without raw html execution", () => {
    const wrapper = mount(MarkdownRenderer, {
      props: {
        content: "# 标题\n\n- 条目\n\n<script>alert(1)</script>"
      }
    });

    expect(wrapper.html()).toContain("<h1>标题</h1>");
    expect(wrapper.html()).toContain("<li>条目</li>");
    expect(wrapper.html()).not.toContain("<script>");
    expect(wrapper.text()).toContain("alert(1)");
  });
});

describe("research components", () => {
  it("emits research form updates and submit", async () => {
    const wrapper = mount(ResearchForm, {
      props: {
        canRetry: false,
        error: "",
        loading: false,
        searchApi: "",
        searchOptions: ["duckduckgo"],
        topic: ""
      }
    });

    await wrapper.get("textarea").setValue("新的研究主题");
    await wrapper.get("select").setValue("duckduckgo");
    await wrapper.get("form").trigger("submit");

    expect(wrapper.emitted("update:topic")?.[0]).toEqual(["新的研究主题"]);
    expect(wrapper.emitted("update:searchApi")?.[0]).toEqual(["duckduckgo"]);
    expect(wrapper.emitted("submit")).toHaveLength(1);
  });

  it("renders task status and emits selection", async () => {
    const tasks = [
      {
        id: 1,
        title: "检索市场",
        intent: "寻找证据",
        query: "AI market",
        status: "completed",
        summary: "",
        sourcesSummary: "",
        sourceItems: [],
        notices: [],
        noteId: null,
        notePath: null,
        toolCalls: []
      }
    ] satisfies TodoTaskView[];

    const wrapper = mount(TaskList, {
      props: {
        activeTaskId: null,
        tasks
      }
    });

    await wrapper.get("button").trigger("click");

    expect(wrapper.text()).toContain("检索市场");
    expect(wrapper.text()).toContain("已完成");
    expect(wrapper.emitted("select")?.[0]).toEqual([1]);
  });

  it("renders task summary as markdown", () => {
    const wrapper = mount(SummaryBlock, {
      props: {
        highlight: false,
        loading: false,
        summary: "## 子任务结论\n\n- 关键发现\n- 后续风险"
      }
    });

    expect(wrapper.html()).toContain("<h2>子任务结论</h2>");
    expect(wrapper.html()).toContain("<li>关键发现</li>");
    expect(wrapper.html()).not.toContain("<pre");
  });
});
