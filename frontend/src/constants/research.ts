export const SEARCH_OPTIONS = [
  "advanced",
  "duckduckgo",
  "tavily",
  "perplexity",
  "searxng"
] as const;

export const TASK_STATUS_LABEL: Record<string, string> = {
  pending: "待执行",
  in_progress: "进行中",
  completed: "已完成",
  skipped: "已跳过",
  failed: "失败"
};

export const TASK_STATUS_TONE: Record<string, string> = {
  pending: "neutral",
  in_progress: "info",
  completed: "success",
  skipped: "warning",
  failed: "danger"
};

export const MAX_PROGRESS_LOGS = 160;

export const TOOL_RESULT_PREVIEW_LIMIT = 900;
