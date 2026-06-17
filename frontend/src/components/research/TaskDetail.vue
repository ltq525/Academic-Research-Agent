<template>
  <article class="task-detail" aria-label="任务详情">
    <template v-if="task">
      <header class="task-header">
        <div class="task-copy">
          <div class="title-row">
            <h3>{{ task.title }}</h3>
            <StatusTag :status="task.status" />
          </div>
          <p v-if="task.intent">{{ task.intent }}</p>
        </div>
        <div class="chip-group">
          <span class="meta-chip">查询：{{ task.query }}</span>
          <span v-if="task.noteId" class="meta-chip success">笔记：{{ task.noteId }}</span>
          <span v-if="task.notePath" class="path-chip">
            <span>{{ task.notePath }}</span>
            <CopyButton
              :value="task.notePath"
              aria-label="复制任务笔记路径"
              @copy="$emit('copy', $event)"
            />
          </span>
        </div>
      </header>

      <section v-if="task.notices.length" class="notice-block">
        <h4>系统提示</h4>
        <ul>
          <li v-for="(notice, index) in task.notices" :key="`${notice}-${index}`">
            {{ notice }}
          </li>
        </ul>
      </section>

      <SourcesBlock :highlight="sourcesHighlight" :sources="task.sourceItems" />
      <SummaryBlock
        :highlight="summaryHighlight"
        :loading="loading && task.status === 'in_progress'"
        :summary="task.summary"
      />
      <ToolCallPanel
        :highlight="toolHighlight"
        :tool-calls="task.toolCalls"
        @copy="$emit('copy', $event)"
      />
    </template>
    <EmptyState
      v-else
      title="等待任务规划"
      description="研究开始后，规划出的任务会显示在这里。"
    />
  </article>
</template>

<script setup lang="ts">
import type { TodoTaskView } from "../../types/research";
import CopyButton from "../common/CopyButton.vue";
import EmptyState from "../common/EmptyState.vue";
import StatusTag from "../common/StatusTag.vue";
import SourcesBlock from "./SourcesBlock.vue";
import SummaryBlock from "./SummaryBlock.vue";
import ToolCallPanel from "./ToolCallPanel.vue";

defineProps<{
  loading: boolean;
  sourcesHighlight: boolean;
  summaryHighlight: boolean;
  task: TodoTaskView | null;
  toolHighlight: boolean;
}>();

defineEmits<{
  copy: [value: string | null | undefined];
}>();
</script>

<style scoped>
.task-detail {
  display: grid;
  gap: var(--space-4);
  min-width: 0;
  padding: var(--space-4);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
}

.task-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-4);
}

.task-copy {
  min-width: 0;
  display: grid;
  gap: var(--space-2);
}

.title-row {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  flex-wrap: wrap;
}

h3,
h4,
p {
  margin: 0;
}

h3 {
  font-size: 18px;
}

p {
  color: var(--color-text-muted);
  line-height: 1.6;
}

.chip-group {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: var(--space-2);
  min-width: 220px;
}

.meta-chip,
.path-chip {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  max-width: 360px;
  min-height: 30px;
  padding: 4px 10px;
  border: 1px solid rgba(37, 99, 235, 0.2);
  border-radius: 999px;
  background: rgba(37, 99, 235, 0.08);
  color: #1d4ed8;
  font-size: 12px;
  font-weight: 700;
}

.success {
  border-color: rgba(34, 197, 94, 0.22);
  background: rgba(34, 197, 94, 0.12);
  color: #15803d;
}

.path-chip span {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.notice-block {
  display: grid;
  gap: var(--space-2);
  padding: var(--space-3);
  border: 1px solid rgba(37, 99, 235, 0.18);
  border-radius: var(--radius-sm);
  background: rgba(37, 99, 235, 0.06);
}

.notice-block h4 {
  font-size: 14px;
}

.notice-block ul {
  display: grid;
  gap: var(--space-1);
  margin: 0;
  padding-left: var(--space-4);
  color: var(--color-text-muted);
  font-size: 13px;
}

@media (max-width: 680px) {
  .task-header {
    flex-direction: column;
  }

  .chip-group {
    justify-content: flex-start;
    min-width: 0;
    width: 100%;
  }

  .meta-chip,
  .path-chip {
    max-width: 100%;
    border-radius: var(--radius-sm);
  }
}
</style>
