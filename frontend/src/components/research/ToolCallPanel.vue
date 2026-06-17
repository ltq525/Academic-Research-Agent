<template>
  <section v-if="toolCalls.length" class="content-block" :class="{ highlight }">
    <div class="block-heading">
      <h3>工具调用记录</h3>
      <span>{{ toolCalls.length }} 条</span>
    </div>
    <ul class="tool-list">
      <li
        v-for="entry in toolCalls"
        :key="`${entry.eventId}-${entry.timestamp}`"
        class="tool-entry"
      >
        <div class="tool-entry-header">
          <strong>#{{ entry.eventId }} {{ entry.agent }} -> {{ entry.tool }}</strong>
          <span v-if="entry.noteId">笔记：{{ entry.noteId }}</span>
        </div>
        <div v-if="entry.notePath" class="tool-path">
          <span>{{ entry.notePath }}</span>
          <CopyButton
            :value="entry.notePath"
            aria-label="复制工具调用笔记路径"
            @copy="$emit('copy', $event)"
          />
        </div>
        <p class="tool-subtitle">参数</p>
        <pre class="block-pre compact">{{ formatToolParameters(entry.parameters) }}</pre>
        <template v-if="entry.result">
          <p class="tool-subtitle">执行结果</p>
          <pre class="block-pre compact">{{ formatToolResult(entry.result) }}</pre>
        </template>
      </li>
    </ul>
  </section>
</template>

<script setup lang="ts">
import type { ToolCallLog } from "../../types/research";
import { formatToolParameters, formatToolResult } from "../../utils/research";
import CopyButton from "../common/CopyButton.vue";

defineProps<{
  highlight: boolean;
  toolCalls: ToolCallLog[];
}>();

defineEmits<{
  copy: [value: string | null | undefined];
}>();
</script>

<style scoped>
.content-block {
  display: grid;
  gap: var(--space-4);
  padding: var(--space-4);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
}

.block-heading,
.tool-entry-header,
.tool-path {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}

h3,
p {
  margin: 0;
}

h3 {
  font-size: 16px;
}

.block-heading span,
.tool-entry-header span {
  color: var(--color-text-subtle);
  font-size: 12px;
  font-weight: 800;
}

.tool-list {
  display: grid;
  gap: var(--space-3);
  margin: 0;
  padding: 0;
  list-style: none;
}

.tool-entry {
  display: grid;
  gap: var(--space-3);
  padding: var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface-muted);
}

.tool-path {
  align-items: flex-start;
  padding: var(--space-2);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
}

.tool-path span {
  min-width: 0;
  color: #0369a1;
  font-size: 12px;
  word-break: break-all;
}

.tool-subtitle {
  color: var(--color-text-muted);
  font-size: 13px;
  font-weight: 800;
}
</style>
