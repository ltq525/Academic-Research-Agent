<template>
  <section class="content-block" :class="{ highlight }" aria-labelledby="sources-title">
    <div class="block-heading">
      <h3 id="sources-title">最新来源</h3>
      <span>{{ sources.length }} 条</span>
    </div>
    <ul v-if="sources.length" class="sources-list">
      <li v-for="(item, index) in sources" :key="`${item.title}-${index}`">
        <a
          class="source-link"
          :href="item.url || '#'"
          target="_blank"
          rel="noopener noreferrer"
        >
          {{ item.title || item.url || `来源 ${index + 1}` }}
        </a>
        <p v-if="item.snippet">{{ item.snippet }}</p>
        <p v-if="item.raw" class="source-raw">{{ item.raw }}</p>
      </li>
    </ul>
    <EmptyState
      v-else
      title="暂无可用来源"
      description="完成搜索后，这里会显示网页来源和摘要证据。"
    />
  </section>
</template>

<script setup lang="ts">
import type { SourceItem } from "../../types/research";
import EmptyState from "../common/EmptyState.vue";

defineProps<{
  highlight: boolean;
  sources: SourceItem[];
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

h3,
p {
  margin: 0;
}

h3 {
  font-size: 16px;
}

.block-heading span {
  color: var(--color-text-subtle);
  font-size: 12px;
  font-weight: 800;
}

.sources-list {
  display: grid;
  gap: var(--space-3);
  margin: 0;
  padding: 0;
  list-style: none;
}

.sources-list li {
  display: grid;
  gap: var(--space-2);
  padding: var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface-muted);
}

.source-link {
  color: var(--color-primary);
  font-weight: 800;
  text-decoration: none;
  word-break: break-word;
}

.source-link:hover {
  text-decoration: underline;
}

.sources-list p {
  color: var(--color-text-muted);
  font-size: 13px;
  line-height: 1.65;
}

.source-raw {
  color: var(--color-text-subtle);
}
</style>
