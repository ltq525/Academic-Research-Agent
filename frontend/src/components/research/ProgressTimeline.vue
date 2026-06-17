<template>
  <section class="timeline-card" aria-label="流程日志">
    <TransitionGroup v-if="logs.length" name="timeline" tag="ul" class="timeline">
      <li v-for="(log, index) in logs" :key="`${log}-${index}`">
        <span class="timeline-node" aria-hidden="true"></span>
        <p>{{ log }}</p>
      </li>
    </TransitionGroup>
    <EmptyState
      v-else
      title="等待流程日志"
      description="提交研究后，这里会显示任务规划、搜索和总结进度。"
    />
  </section>
</template>

<script setup lang="ts">
import EmptyState from "../common/EmptyState.vue";

defineProps<{
  logs: string[];
}>();
</script>

<style scoped>
.timeline-card {
  max-height: 220px;
  overflow-y: auto;
  padding: var(--space-4);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
}

.timeline {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  margin: 0;
  padding: 0 0 0 var(--space-4);
  list-style: none;
}

.timeline::before {
  content: "";
  position: absolute;
  top: 8px;
  bottom: 8px;
  left: 4px;
  width: 2px;
  background: rgba(37, 99, 235, 0.18);
}

.timeline li {
  position: relative;
  padding-left: var(--space-4);
  color: var(--color-text);
  font-size: 14px;
}

.timeline p {
  margin: 0;
  line-height: 1.55;
}

.timeline-node {
  position: absolute;
  top: 6px;
  left: -3px;
  width: 10px;
  height: 10px;
  border: 2px solid #ffffff;
  border-radius: 999px;
  background: var(--color-primary);
}

.timeline-enter-active,
.timeline-leave-active {
  transition: opacity 0.25s ease, transform 0.25s ease;
}

.timeline-enter-from,
.timeline-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
</style>
