<template>
  <section class="research-form-card" aria-labelledby="research-form-title">
    <header class="form-header">
      <div class="logo" aria-hidden="true">
        <svg viewBox="0 0 24 24">
          <path
            d="M12 2.5c-.7 0-1.4.2-2 .6L4.6 7C3.6 7.6 3 8.7 3 9.9v4.2c0 1.2.6 2.3 1.6 2.9l5.4 3.9c1.2.8 2.8.8 4 0l5.4-3.9c1-.7 1.6-1.7 1.6-2.9V9.9c0-1.2-.6-2.3-1.6-2.9L14 3.1a3.6 3.6 0 0 0-2-.6Z"
          />
        </svg>
      </div>
      <div>
        <p class="eyebrow">StartAgent Deep Researcher</p>
        <h1 id="research-form-title">深度研究助手</h1>
        <p class="description">输入研究主题，实时查看任务拆解、来源证据和最终报告。</p>
      </div>
    </header>

    <form class="form" @submit.prevent="$emit('submit')">
      <label class="field">
        <span>研究主题</span>
        <textarea
          :value="topic"
          placeholder="例如：探索多模态模型在 2026 年的关键突破"
          rows="5"
          required
          :disabled="loading"
          @input="$emit('update:topic', ($event.target as HTMLTextAreaElement).value)"
        />
        <small>建议写成一个清晰问题，包含时间范围、行业或对象。</small>
      </label>

      <label class="field">
        <span>搜索引擎</span>
        <select
          :value="searchApi"
          :disabled="loading"
          @change="$emit('update:searchApi', ($event.target as HTMLSelectElement).value)"
        >
          <option value="">沿用后端配置</option>
          <option v-for="option in searchOptions" :key="option" :value="option">
            {{ option }}
          </option>
        </select>
      </label>

      <ErrorState
        v-if="error"
        title="无法开始研究"
        :message="error"
        :retry-label="canRetry ? '重试' : ''"
        @retry="$emit('retry')"
      />

      <div class="form-actions">
        <button class="primary-button" type="submit" :disabled="loading">
          <span v-if="loading" class="button-spinner" aria-hidden="true"></span>
          {{ loading ? "研究进行中" : "开始研究" }}
        </button>
        <button
          v-if="loading"
          type="button"
          class="ghost-button"
          @click="$emit('cancel')"
        >
          取消研究
        </button>
      </div>
    </form>
  </section>
</template>

<script setup lang="ts">
import ErrorState from "../common/ErrorState.vue";

defineProps<{
  canRetry: boolean;
  error: string;
  loading: boolean;
  searchApi: string;
  searchOptions: readonly string[];
  topic: string;
}>();

defineEmits<{
  cancel: [];
  retry: [];
  submit: [];
  "update:searchApi": [value: string];
  "update:topic": [value: string];
}>();
</script>

<style scoped>
.research-form-card {
  width: min(100%, 640px);
  padding: var(--space-8);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  background: rgba(255, 255, 255, 0.96);
  box-shadow: var(--shadow-lg);
}

.form-header {
  display: flex;
  gap: var(--space-4);
  align-items: center;
  margin-bottom: var(--space-6);
}

.logo {
  display: grid;
  flex: 0 0 auto;
  width: 52px;
  height: 52px;
  place-items: center;
  border-radius: var(--radius-md);
  background: var(--color-primary);
  box-shadow: var(--shadow-md);
}

.logo svg {
  width: 28px;
  height: 28px;
  fill: #ffffff;
}

.eyebrow {
  margin: 0 0 var(--space-1);
  color: var(--color-primary);
  font-size: 12px;
  font-weight: 800;
  text-transform: uppercase;
}

h1 {
  margin: 0;
  font-size: 28px;
  line-height: 1.2;
}

.description {
  margin: var(--space-2) 0 0;
  color: var(--color-text-muted);
  font-size: 14px;
}

.form {
  display: grid;
  gap: var(--space-5);
}

.field {
  display: grid;
  gap: var(--space-2);
}

.field span {
  color: var(--color-text);
  font-weight: 700;
}

.field small {
  color: var(--color-text-subtle);
  font-size: 12px;
}

.form-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
  align-items: center;
}

@media (max-width: 560px) {
  .research-form-card {
    padding: var(--space-5);
  }

  .form-header {
    align-items: flex-start;
  }

  h1 {
    font-size: 24px;
  }
}
</style>
