<template>
  <aside class="sidebar" aria-label="研究信息">
    <div class="sidebar-top">
      <button
        class="ghost-button compact back-button"
        type="button"
        :disabled="loading"
        @click="$emit('back')"
      >
        返回
      </button>
      <div>
        <p class="eyebrow">Research Workspace</p>
        <h2>深度研究助手</h2>
      </div>
    </div>

    <section class="info-group">
      <div class="info-item">
        <span>研究主题</span>
        <p class="topic">{{ topic }}</p>
      </div>
      <div v-if="searchApi" class="info-item">
        <span>搜索引擎</span>
        <p>{{ searchApi }}</p>
      </div>
      <div class="info-item">
        <span>研究进度</span>
        <div class="progress-bar" aria-hidden="true">
          <div class="progress-fill" :style="{ width: progressPercent }"></div>
        </div>
        <p class="progress-text">{{ completedTasks }} / {{ totalTasks || 0 }} 任务完成</p>
      </div>
    </section>

    <button class="primary-button full-width" type="button" @click="$emit('newResearch')">
      开始新研究
    </button>
  </aside>
</template>

<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{
  completedTasks: number;
  loading: boolean;
  searchApi: string;
  topic: string;
  totalTasks: number;
}>();

defineEmits<{
  back: [];
  newResearch: [];
}>();

const progressPercent = computed(() => {
  if (!props.totalTasks) {
    return "0%";
  }
  return `${Math.round((props.completedTasks / props.totalTasks) * 100)}%`;
});
</script>

<style scoped>
.sidebar {
  min-height: 100vh;
  padding: var(--space-6);
  border-right: 1px solid var(--color-border);
  background: rgba(255, 255, 255, 0.94);
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
  min-width: 0;
}

.sidebar-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-4);
}

.back-button {
  flex: 0 0 auto;
  order: 2;
}

.eyebrow {
  margin: 0 0 var(--space-1);
  color: var(--color-text-subtle);
  font-size: 12px;
  font-weight: 800;
  text-transform: uppercase;
}

h2 {
  margin: 0;
  font-size: 24px;
  line-height: 1.2;
}

.info-group {
  display: grid;
  gap: var(--space-5);
  flex: 1;
  align-content: start;
}

.info-item {
  display: grid;
  gap: var(--space-2);
}

.info-item span {
  color: var(--color-text-subtle);
  font-size: 12px;
  font-weight: 800;
  text-transform: uppercase;
}

.info-item p {
  margin: 0;
  color: var(--color-text);
  line-height: 1.6;
}

.topic {
  padding: var(--space-3);
  border-left: 3px solid var(--color-primary);
  border-radius: var(--radius-sm);
  background: var(--color-surface-muted);
  font-weight: 700;
  overflow-wrap: anywhere;
}

.progress-bar {
  height: 8px;
  overflow: hidden;
  border-radius: 999px;
  background: rgba(100, 116, 139, 0.14);
}

.progress-fill {
  height: 100%;
  border-radius: inherit;
  background: var(--color-primary);
  transition: width 0.35s ease;
}

.progress-text {
  color: var(--color-text-muted);
  font-size: 13px;
}

.full-width {
  width: 100%;
}

@media (max-width: 900px) {
  .sidebar {
    min-height: auto;
    border-right: none;
    border-bottom: 1px solid var(--color-border);
  }

  .info-group {
    grid-template-columns: minmax(0, 1.4fr) minmax(160px, 0.6fr);
    align-items: start;
  }

  .info-item:first-child {
    grid-row: span 2;
  }
}

@media (max-width: 680px) {
  .sidebar {
    padding: var(--space-4);
  }

  .sidebar-top {
    flex-direction: column;
  }

  .back-button {
    order: 0;
  }

  .info-group {
    grid-template-columns: 1fr;
  }

  .info-item:first-child {
    grid-row: auto;
  }
}
</style>
