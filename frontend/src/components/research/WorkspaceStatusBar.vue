<template>
  <header class="status-bar">
    <div class="status-copy">
      <div class="status-chip" :class="{ active: loading }">
        <span class="dot" aria-hidden="true"></span>
        {{ loading ? "研究进行中" : "研究流程完成" }}
      </div>
      <p>
        任务进度：{{ completedTasks }} / {{ totalTasks || 1 }}
        · 阶段记录 {{ logCount }} 条
      </p>
    </div>
    <div class="status-actions">
      <button type="button" class="ghost-button compact" @click="$emit('toggleLogs')">
        {{ logsCollapsed ? "展开流程" : "收起流程" }}
      </button>
      <button
        v-if="canRetry"
        type="button"
        class="ghost-button compact danger"
        @click="$emit('retry')"
      >
        重试
      </button>
    </div>
  </header>
</template>

<script setup lang="ts">
defineProps<{
  canRetry: boolean;
  completedTasks: number;
  loading: boolean;
  logCount: number;
  logsCollapsed: boolean;
  totalTasks: number;
}>();

defineEmits<{
  retry: [];
  toggleLogs: [];
}>();
</script>

<style scoped>
.status-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-4);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
}

.status-copy {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  flex-wrap: wrap;
}

.status-copy p {
  margin: 0;
  color: var(--color-text-muted);
  font-size: 13px;
}

.status-chip {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  min-height: 32px;
  padding: 5px 12px;
  border: 1px solid rgba(37, 99, 235, 0.2);
  border-radius: 999px;
  background: rgba(37, 99, 235, 0.08);
  color: #1d4ed8;
  font-size: 13px;
  font-weight: 800;
}

.status-chip.active .dot {
  animation: pulse 1.3s ease-in-out infinite;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 999px;
  background: var(--color-primary);
}

.status-actions {
  display: flex;
  gap: var(--space-2);
  flex-wrap: wrap;
}

@media (max-width: 640px) {
  .status-bar {
    align-items: stretch;
    flex-direction: column;
  }
}
</style>
