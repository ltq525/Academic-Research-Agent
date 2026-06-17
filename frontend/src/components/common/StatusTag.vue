<template>
  <span class="status-tag" :class="tone">{{ label }}</span>
</template>

<script setup lang="ts">
import { computed } from "vue";

import { TASK_STATUS_LABEL, TASK_STATUS_TONE } from "../../constants/research";

const props = defineProps<{
  status: string;
}>();

const label = computed(() => TASK_STATUS_LABEL[props.status] ?? props.status);
const tone = computed(() => TASK_STATUS_TONE[props.status] ?? "neutral");
</script>

<style scoped>
.status-tag {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 24px;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  white-space: nowrap;
}

.neutral {
  color: var(--color-text-muted);
  background: rgba(100, 116, 139, 0.12);
}

.info {
  color: #1d4ed8;
  background: rgba(37, 99, 235, 0.12);
}

.success {
  color: #15803d;
  background: rgba(34, 197, 94, 0.14);
}

.warning {
  color: #92400e;
  background: rgba(245, 158, 11, 0.16);
}

.danger {
  color: var(--color-danger);
  background: rgba(220, 38, 38, 0.12);
}
</style>
