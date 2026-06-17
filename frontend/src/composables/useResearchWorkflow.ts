import { computed, onBeforeUnmount, reactive, ref } from "vue";

import { MAX_PROGRESS_LOGS } from "../constants/research";
import { runResearchStream } from "../services/api";
import type {
  ResearchFormState,
  ResearchStreamEvent,
  TodoTaskView,
  ToolCallLog
} from "../types/research";
import {
  ensureRecord,
  extractOptionalString,
  findTask,
  parseSources
} from "../utils/research";

function createTaskFromPayload(
  item: Record<string, unknown>,
  index: number,
  fallbackTopic: string
): TodoTaskView {
  const rawId =
    typeof item.id === "number"
      ? item.id
      : typeof item.id === "string"
        ? Number(item.id)
        : index + 1;
  const id = Number.isFinite(rawId) ? Number(rawId) : index + 1;

  return {
    id,
    title:
      typeof item.title === "string" && item.title.trim()
        ? item.title.trim()
        : `任务${id}`,
    intent:
      typeof item.intent === "string" && item.intent.trim()
        ? item.intent.trim()
        : "探索与主题相关的关键信息",
    query:
      typeof item.query === "string" && item.query.trim()
        ? item.query.trim()
        : fallbackTopic,
    status:
      typeof item.status === "string" && item.status.trim()
        ? item.status.trim()
        : "pending",
    summary: "",
    sourcesSummary: "",
    sourceItems: [],
    notices: [],
    noteId: extractOptionalString(item.note_id),
    notePath: extractOptionalString(item.note_path),
    toolCalls: []
  };
}

function applyNoteMetadata(
  task: TodoTaskView,
  payload: Record<string, unknown>
): void {
  const noteId = extractOptionalString(payload.note_id);
  if (noteId) {
    task.noteId = noteId;
  }
  const notePath = extractOptionalString(payload.note_path);
  if (notePath) {
    task.notePath = notePath;
  }
}

function upsertTaskMetadata(
  task: TodoTaskView,
  payload: Record<string, unknown>
): void {
  if (typeof payload.title === "string" && payload.title.trim()) {
    task.title = payload.title.trim();
  }
  if (typeof payload.intent === "string" && payload.intent.trim()) {
    task.intent = payload.intent.trim();
  }
  if (typeof payload.query === "string" && payload.query.trim()) {
    task.query = payload.query.trim();
  }
}

export function useResearchWorkflow() {
  const form = reactive<ResearchFormState>({
    topic: "",
    searchApi: ""
  });

  const loading = ref(false);
  const error = ref("");
  const progressLogs = ref<string[]>([]);
  const logsCollapsed = ref(false);
  const isExpanded = ref(false);
  const lastSubmittedTopic = ref("");
  const copiedPath = ref("");

  const todoTasks = ref<TodoTaskView[]>([]);
  const activeTaskId = ref<number | null>(null);
  const reportMarkdown = ref("");

  const summaryHighlight = ref(false);
  const sourcesHighlight = ref(false);
  const reportHighlight = ref(false);
  const toolHighlight = ref(false);

  let currentController: AbortController | null = null;

  const totalTasks = computed(() => todoTasks.value.length);
  const completedTasks = computed(
    () => todoTasks.value.filter((task) => task.status === "completed").length
  );
  const hasWorkspaceContent = computed(
    () =>
      todoTasks.value.length > 0 ||
      Boolean(reportMarkdown.value) ||
      progressLogs.value.length > 0 ||
      loading.value ||
      Boolean(error.value)
  );
  const currentTask = computed(() => {
    if (activeTaskId.value !== null) {
      return (
        todoTasks.value.find((task) => task.id === activeTaskId.value) ?? null
      );
    }
    return todoTasks.value[0] ?? null;
  });
  const canRetry = computed(
    () => Boolean(error.value) && !loading.value && Boolean(lastSubmittedTopic.value)
  );

  const addLog = (message: string) => {
    if (!message.trim()) {
      return;
    }
    progressLogs.value.push(message);
    if (progressLogs.value.length > MAX_PROGRESS_LOGS) {
      progressLogs.value = progressLogs.value.slice(-MAX_PROGRESS_LOGS);
    }
  };

  const pulse = (flag: typeof summaryHighlight) => {
    flag.value = false;
    requestAnimationFrame(() => {
      flag.value = true;
      window.setTimeout(() => {
        flag.value = false;
      }, 900);
    });
  };

  const resetWorkflowState = () => {
    todoTasks.value = [];
    activeTaskId.value = null;
    reportMarkdown.value = "";
    progressLogs.value = [];
    copiedPath.value = "";
    summaryHighlight.value = false;
    sourcesHighlight.value = false;
    reportHighlight.value = false;
    toolHighlight.value = false;
    logsCollapsed.value = false;
  };

  const updateTaskSources = (
    task: TodoTaskView,
    sourcesText: string
  ): void => {
    task.sourcesSummary = sourcesText;
    task.sourceItems = parseSources(sourcesText);
    if (activeTaskId.value === task.id) {
      pulse(sourcesHighlight);
    }
  };

  const handleStreamEvent = (event: ResearchStreamEvent) => {
    if (event.type === "status") {
      const message =
        typeof event.message === "string" && event.message.trim()
          ? event.message
          : "流程状态更新";
      addLog(message);

      const payload = event as Record<string, unknown>;
      const task = findTask(todoTasks.value, payload.task_id);
      if (task) {
        task.notices.push(message);
        applyNoteMetadata(task, payload);
      }
      return;
    }

    if (event.type === "todo_list") {
      const tasks = Array.isArray(event.tasks)
        ? (event.tasks as Record<string, unknown>[])
        : [];

      todoTasks.value = tasks.map((item, index) =>
        createTaskFromPayload(item, index, form.topic.trim())
      );

      if (todoTasks.value.length) {
        activeTaskId.value = todoTasks.value[0].id;
        addLog("已生成任务清单");
      } else {
        addLog("未生成任务清单，使用默认任务继续");
      }
      return;
    }

    if (event.type === "task_status") {
      const payload = event as Record<string, unknown>;
      const task = findTask(todoTasks.value, event.task_id);
      if (!task) {
        return;
      }

      upsertTaskMetadata(task, payload);
      applyNoteMetadata(task, payload);
      const status =
        typeof event.status === "string" && event.status.trim()
          ? event.status.trim()
          : task.status;
      task.status = status;

      if (status === "in_progress") {
        task.summary = "";
        task.sourcesSummary = "";
        task.sourceItems = [];
        task.notices = [];
        activeTaskId.value = task.id;
        addLog(`开始执行任务：${task.title}`);
      } else if (status === "completed") {
        if (typeof event.summary === "string" && event.summary.trim()) {
          task.summary = event.summary.trim();
        }
        if (
          typeof event.sources_summary === "string" &&
          event.sources_summary.trim()
        ) {
          updateTaskSources(task, event.sources_summary.trim());
        }
        addLog(`完成任务：${task.title}`);
        if (activeTaskId.value === task.id) {
          pulse(summaryHighlight);
          pulse(sourcesHighlight);
        }
      } else if (status === "skipped") {
        addLog(`任务跳过：${task.title}`);
      } else if (status === "failed") {
        addLog(`任务失败：${task.title}`);
      }
      return;
    }

    if (event.type === "sources") {
      const payload = event as Record<string, unknown>;
      const task = findTask(todoTasks.value, event.task_id);
      if (!task) {
        return;
      }

      const latestText = [
        payload.latest_sources,
        payload.sources_summary,
        payload.raw_context
      ]
        .map((value) => (typeof value === "string" ? value.trim() : ""))
        .find((value) => value);

      if (latestText) {
        updateTaskSources(task, latestText);
        addLog(`已更新任务来源：${task.title}`);
      }

      if (typeof payload.backend === "string") {
        addLog(`当前使用搜索后端：${payload.backend}`);
      }

      applyNoteMetadata(task, payload);
      return;
    }

    if (event.type === "task_summary_chunk") {
      const payload = event as Record<string, unknown>;
      const task = findTask(todoTasks.value, event.task_id);
      if (!task) {
        return;
      }
      task.summary += typeof event.content === "string" ? event.content : "";
      applyNoteMetadata(task, payload);
      if (activeTaskId.value === task.id) {
        pulse(summaryHighlight);
      }
      return;
    }

    if (event.type === "tool_call") {
      const payload = event as Record<string, unknown>;
      const eventId =
        typeof payload.event_id === "number" ? payload.event_id : Date.now();
      const agent =
        typeof payload.agent === "string" && payload.agent.trim()
          ? payload.agent.trim()
          : "Agent";
      const tool =
        typeof payload.tool === "string" && payload.tool.trim()
          ? payload.tool.trim()
          : "tool";
      const noteId = extractOptionalString(payload.note_id);
      const notePath = extractOptionalString(payload.note_path);
      const result = typeof payload.result === "string" ? payload.result : "";

      const task = findTask(todoTasks.value, payload.task_id);
      const entry: ToolCallLog = {
        eventId,
        agent,
        tool,
        parameters: ensureRecord(payload.parameters),
        result,
        noteId,
        notePath,
        timestamp: Date.now()
      };

      if (task) {
        task.toolCalls.push(entry);
        if (noteId) {
          task.noteId = noteId;
        }
        if (notePath) {
          task.notePath = notePath;
        }
        addLog(
          noteId
            ? `${agent} 调用了 ${tool}（任务 ${task.id}，笔记 ${noteId}）`
            : `${agent} 调用了 ${tool}（任务 ${task.id}）`
        );
        if (activeTaskId.value === task.id) {
          pulse(toolHighlight);
        }
      } else {
        addLog(`${agent} 调用了 ${tool}`);
      }
      return;
    }

    if (event.type === "report_note") {
      const noteId = extractOptionalString(event.note_id);
      const notePath = extractOptionalString(event.note_path);
      if (noteId || notePath) {
        addLog(`最终报告笔记已保存${noteId ? `：${noteId}` : ""}`);
      }
      return;
    }

    if (event.type === "final_report") {
      const report =
        typeof event.report === "string" && event.report.trim()
          ? event.report.trim()
          : "";
      reportMarkdown.value = report || "报告生成失败，未获得有效内容";
      pulse(reportHighlight);
      addLog("最终报告已生成");
      return;
    }

    if (event.type === "error") {
      const detail =
        typeof event.detail === "string" && event.detail.trim()
          ? event.detail
          : "研究过程中发生错误";
      error.value = detail;
      addLog("研究失败，已停止流程");
    }
  };

  const submitResearch = async () => {
    if (!form.topic.trim()) {
      error.value = "请输入研究主题";
      return;
    }

    if (currentController) {
      currentController.abort();
      currentController = null;
    }

    loading.value = true;
    error.value = "";
    isExpanded.value = true;
    lastSubmittedTopic.value = form.topic.trim();
    resetWorkflowState();

    const controller = new AbortController();
    currentController = controller;

    try {
      await runResearchStream(
        {
          topic: form.topic.trim(),
          search_api: form.searchApi || undefined
        },
        handleStreamEvent,
        { signal: controller.signal }
      );

      if (!reportMarkdown.value) {
        reportMarkdown.value = "暂无生成的报告";
      }
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        addLog("已取消当前研究任务");
      } else {
        error.value = err instanceof Error ? err.message : "请求失败";
        addLog("研究请求失败，可检查后端服务后重试");
      }
    } finally {
      loading.value = false;
      if (currentController === controller) {
        currentController = null;
      }
    }
  };

  const retryResearch = async () => {
    if (!lastSubmittedTopic.value) {
      return;
    }
    form.topic = lastSubmittedTopic.value;
    await submitResearch();
  };

  const cancelResearch = () => {
    if (!loading.value || !currentController) {
      return;
    }
    addLog("正在尝试取消当前研究任务...");
    currentController.abort();
  };

  const goBack = () => {
    if (!loading.value) {
      isExpanded.value = false;
    }
  };

  const startNewResearch = () => {
    if (loading.value) {
      cancelResearch();
    }
    resetWorkflowState();
    isExpanded.value = false;
    form.topic = "";
    form.searchApi = "";
    error.value = "";
  };

  const copyNotePath = async (path: string | null | undefined) => {
    if (!path) {
      return;
    }

    try {
      await navigator.clipboard.writeText(path);
      copiedPath.value = path;
      addLog(`已复制笔记路径：${path}`);
    } catch {
      window.prompt("复制以下笔记路径", path);
      addLog("请手动复制笔记路径");
    }
  };

  onBeforeUnmount(() => {
    if (currentController) {
      currentController.abort();
      currentController = null;
    }
  });

  return {
    activeTaskId,
    canRetry,
    cancelResearch,
    completedTasks,
    copyNotePath,
    copiedPath,
    currentTask,
    error,
    form,
    goBack,
    hasWorkspaceContent,
    isExpanded,
    loading,
    logsCollapsed,
    progressLogs,
    reportHighlight,
    reportMarkdown,
    retryResearch,
    sourcesHighlight,
    startNewResearch,
    submitResearch,
    summaryHighlight,
    todoTasks,
    toolHighlight,
    totalTasks
  };
}
