<template>
  <div class="empty-state" role="status">
    <div class="empty-icon" aria-hidden="true">{{ icon }}</div>
    <div>
      <p class="empty-title">{{ title }}</p>
      <p v-if="description" class="empty-description">{{ description }}</p>
    </div>
    <button v-if="actionLabel" type="button" class="ghost-button" @click="$emit('action')">
      {{ actionLabel }}
    </button>
  </div>
</template>

<script setup lang="ts">
defineEmits<{
  action: [];
}>();

withDefaults(
  defineProps<{
    title: string;
    description?: string;
    actionLabel?: string;
    icon?: string;
  }>(),
  {
    description: "",
    actionLabel: "",
    icon: "-"
  }
);
</script>

<style scoped>
.empty-state {
  display: grid;
  gap: var(--space-3);
  place-items: center;
  padding: var(--space-6);
  border: 1px dashed var(--color-border-strong);
  border-radius: var(--radius-md);
  background: var(--color-surface-muted);
  color: var(--color-text-muted);
  text-align: center;
}

.empty-icon {
  display: grid;
  width: 36px;
  height: 36px;
  place-items: center;
  border-radius: 999px;
  background: var(--color-surface);
  color: var(--color-text-subtle);
  font-weight: 700;
}

.empty-title {
  margin: 0;
  color: var(--color-text);
  font-weight: 700;
}

.empty-description {
  margin: var(--space-1) 0 0;
  font-size: 13px;
}
</style>
