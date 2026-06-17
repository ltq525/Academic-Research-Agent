export interface ResearchRequest {
  topic: string;
  search_api?: string;
}

export interface SourceItem {
  title: string;
  url: string;
  snippet: string;
  raw: string;
}

export interface ToolCallLog {
  eventId: number;
  agent: string;
  tool: string;
  parameters: Record<string, unknown>;
  result: string;
  noteId: string | null;
  notePath: string | null;
  timestamp: number;
}

export interface TodoTaskView {
  id: number;
  title: string;
  intent: string;
  query: string;
  status: string;
  summary: string;
  sourcesSummary: string;
  sourceItems: SourceItem[];
  notices: string[];
  noteId: string | null;
  notePath: string | null;
  toolCalls: ToolCallLog[];
}

export type ResearchStreamEvent =
  | {
      type: "status";
      message?: string;
      task_id?: number | string;
      note_id?: string;
      note_path?: string;
      [key: string]: unknown;
    }
  | {
      type: "todo_list";
      tasks?: Record<string, unknown>[];
      [key: string]: unknown;
    }
  | {
      type: "task_status";
      task_id?: number | string;
      status?: string;
      summary?: string;
      sources_summary?: string;
      [key: string]: unknown;
    }
  | {
      type: "sources";
      task_id?: number | string;
      latest_sources?: string;
      sources_summary?: string;
      raw_context?: string;
      backend?: string;
      [key: string]: unknown;
    }
  | {
      type: "task_summary_chunk";
      task_id?: number | string;
      content?: string;
      [key: string]: unknown;
    }
  | {
      type: "tool_call";
      task_id?: number | string;
      event_id?: number;
      agent?: string;
      tool?: string;
      parameters?: Record<string, unknown>;
      result?: string;
      note_id?: string;
      note_path?: string;
      [key: string]: unknown;
    }
  | {
      type: "report_note";
      note_id?: string;
      note_path?: string;
      [key: string]: unknown;
    }
  | {
      type: "final_report";
      report?: string;
      [key: string]: unknown;
    }
  | {
      type: "error";
      detail?: string;
      [key: string]: unknown;
    }
  | {
      type: "done";
      [key: string]: unknown;
    }
  | {
      type: string;
      [key: string]: unknown;
    };

export interface ResearchFormState {
  topic: string;
  searchApi: string;
}
