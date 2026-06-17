<template>
  <aside class="task-list" aria-label="任务清单">
    <div class="section-heading">
      <h3>任务清单</h3>
      <span>{{ tasks.length }} 项</span>
    </div>
    <ul v-if="tasks.length">
      <li
        v-for="task in tasks"
        :key="task.id"
        :class="{ active: task.id === activeTaskId }"
      >
        <button type="button" class="task-button" @click="$emit('select', task.id)">
          <span class="task-title">{{ task.title }}</span>
          <StatusTag :status="task.status" />
        </button>
        <p>{{ task.intent }}</p>
      </li>
    </ul>
    <EmptyState
      v-else
      title="暂无任务"
      description="任务会在研究规划完成后自动出现。"
    />
  </aside>
</template>

<script setup lang="ts">
import type { TodoTaskView } from "../../types/research";
import EmptyState from "../common/EmptyState.vue";
import StatusTag from "../common/StatusTag.vue";

defineProps<{
  activeTaskId: number | null;
  tasks: TodoTaskView[];
}>();

defineEmits<{
  select: [taskId: number];
}>();
</script>

<style scoped>
.task-list {
  display: grid;
  gap: var(--space-4);
  padding: var(--space-4);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
}

.section-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}

h3,
.section-heading span,
p {
  margin: 0;
}

h3 {
  font-size: 16px;
}

.section-heading span {
  color: var(--color-text-subtle);
  font-size: 12px;
  font-weight: 800;
}

ul {
  display: grid;
  gap: var(--space-3);
  margin: 0;
  padding: 0;
  list-style: none;
}

li {
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  background: var(--color-surface-muted);
}

li.active {
  border-color: rgba(37, 99, 235, 0.36);
  background: rgba(37, 99, 235, 0.07);
}

.task-button {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  width: 100%;
  padding: var(--space-3) var(--space-3) var(--space-2);
  border: 0;
  background: transparent;
  color: inherit;
  cursor: pointer;
  text-align: left;
}

.task-title {
  min-width: 0;
  color: var(--color-text);
  font-weight: 800;
}

li p {
  padding: 0 var(--space-3) var(--space-3);
  color: var(--color-text-muted);
  font-size: 13px;
  line-height: 1.55;
}
</style>
