<template>
  <section class="content-block" :class="{ highlight }" aria-labelledby="summary-title">
    <div class="block-heading">
      <h3 id="summary-title">任务总结</h3>
      <LoadingState v-if="loading && !summary" label="等待摘要片段" />
    </div>
    <MarkdownRenderer v-if="summary" :content="summary" />
    <EmptyState
      v-else
      title="暂无任务总结"
      description="任务完成或开始流式总结后，这里会显示摘要内容。"
    />
  </section>
</template>

<script setup lang="ts">
import EmptyState from "../common/EmptyState.vue";
import LoadingState from "../common/LoadingState.vue";
import MarkdownRenderer from "../common/MarkdownRenderer.vue";

defineProps<{
  highlight: boolean;
  loading: boolean;
  summary: string;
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
</style>
