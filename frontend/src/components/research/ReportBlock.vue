<template>
  <section class="content-block" :class="{ highlight }" aria-labelledby="report-title">
    <div class="block-heading">
      <h3 id="report-title">最终报告</h3>
      <span v-if="report">{{ report.length }} 字符</span>
    </div>
    <MarkdownRenderer v-if="report" :content="report" />
    <EmptyState
      v-else
      title="等待最终报告"
      description="所有任务处理完成后，最终研究报告会显示在这里。"
    />
  </section>
</template>

<script setup lang="ts">
import EmptyState from "../common/EmptyState.vue";
import MarkdownRenderer from "../common/MarkdownRenderer.vue";

defineProps<{
  highlight: boolean;
  report: string;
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

.block-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}

h3 {
  margin: 0;
  font-size: 16px;
}

.block-heading span {
  color: var(--color-text-subtle);
  font-size: 12px;
  font-weight: 800;
}

</style>
