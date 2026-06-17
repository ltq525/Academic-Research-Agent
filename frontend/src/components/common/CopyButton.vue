<template>
  <button
    type="button"
    class="copy-button"
    :aria-label="ariaLabel"
    :disabled="!value"
    @click="$emit('copy', value)"
  >
    {{ label }}
  </button>
</template>

<script setup lang="ts">
withDefaults(
  defineProps<{
    value: string | null | undefined;
    label?: string;
    ariaLabel?: string;
  }>(),
  {
    label: "复制",
    ariaLabel: "复制内容"
  }
);

defineEmits<{
  copy: [value: string | null | undefined];
}>();
</script>

<style scoped>
.copy-button {
  min-height: 26px;
  padding: 3px 9px;
  border: 1px solid rgba(14, 165, 233, 0.24);
  border-radius: var(--radius-sm);
  background: rgba(14, 165, 233, 0.1);
  color: #0369a1;
  cursor: pointer;
  font-size: 12px;
  font-weight: 700;
}

.copy-button:hover:not(:disabled) {
  background: rgba(14, 165, 233, 0.16);
}

.copy-button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}
</style>
