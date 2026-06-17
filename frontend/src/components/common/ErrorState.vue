<template>
  <section class="error-state" role="alert" aria-live="polite">
    <div class="error-mark" aria-hidden="true">!</div>
    <div class="error-copy">
      <p class="error-title">{{ title }}</p>
      <p class="error-message">{{ message }}</p>
    </div>
    <button
      v-if="retryLabel"
      type="button"
      class="ghost-button danger"
      @click="$emit('retry')"
    >
      {{ retryLabel }}
    </button>
  </section>
</template>

<script setup lang="ts">
defineEmits<{
  retry: [];
}>();

withDefaults(
  defineProps<{
    title?: string;
    message: string;
    retryLabel?: string;
  }>(),
  {
    title: "操作遇到问题",
    retryLabel: ""
  }
);
</script>

<style scoped>
.error-state {
  display: flex;
  align-items: flex-start;
  gap: var(--space-3);
  padding: var(--space-4);
  border: 1px solid rgba(220, 38, 38, 0.2);
  border-radius: var(--radius-md);
  background: rgba(254, 242, 242, 0.92);
  color: var(--color-danger);
}

.error-mark {
  display: grid;
  flex: 0 0 auto;
  width: 24px;
  height: 24px;
  place-items: center;
  border-radius: 999px;
  background: rgba(220, 38, 38, 0.12);
  font-weight: 800;
}

.error-copy {
  min-width: 0;
  flex: 1;
}

.error-title,
.error-message {
  margin: 0;
}

.error-title {
  color: #991b1b;
  font-weight: 700;
}

.error-message {
  margin-top: var(--space-1);
  font-size: 13px;
  line-height: 1.6;
}
</style>
