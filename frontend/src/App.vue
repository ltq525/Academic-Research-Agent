<template>
  <AppShell :expanded="isExpanded">
    <ResearchForm
      v-if="!isExpanded"
      v-model:topic="form.topic"
      v-model:search-api="form.searchApi"
      :can-retry="canRetry"
      :error="error"
      :loading="loading"
      :search-options="SEARCH_OPTIONS"
      @cancel="cancelResearch"
      @retry="retryResearch"
      @submit="submitResearch"
    />

    <template v-else>
      <ResearchSidebar
        :completed-tasks="completedTasks"
        :loading="loading"
        :search-api="form.searchApi"
        :topic="form.topic"
        :total-tasks="totalTasks"
        @back="goBack"
        @new-research="startNewResearch"
      />

      <section class="workspace-main" aria-label="研究工作台">
        <WorkspaceStatusBar
          :can-retry="canRetry"
          :completed-tasks="completedTasks"
          :loading="loading"
          :log-count="progressLogs.length"
          :logs-collapsed="logsCollapsed"
          :total-tasks="totalTasks"
          @retry="retryResearch"
          @toggle-logs="logsCollapsed = !logsCollapsed"
        />

        <ErrorState
          v-if="error"
          :message="error"
          :retry-label="canRetry ? '重试当前研究' : ''"
          @retry="retryResearch"
        />

        <ProgressTimeline v-show="!logsCollapsed" :logs="progressLogs" />

        <LoadingState
          v-if="loading && !todoTasks.length"
          label="正在规划研究任务"
        />

        <div v-if="hasWorkspaceContent" class="workspace-grid">
          <TaskList
            :active-task-id="activeTaskId"
            :tasks="todoTasks"
            @select="activeTaskId = $event"
          />
          <TaskDetail
            :loading="loading"
            :sources-highlight="sourcesHighlight"
            :summary-highlight="summaryHighlight"
            :task="currentTask"
            :tool-highlight="toolHighlight"
            @copy="copyNotePath"
          />
        </div>

        <ReportBlock
          :highlight="reportHighlight"
          :report="reportMarkdown"
        />
      </section>
    </template>
  </AppShell>
</template>

<script setup lang="ts">
import { SEARCH_OPTIONS } from "./constants/research";
import { useResearchWorkflow } from "./composables/useResearchWorkflow";
import ErrorState from "./components/common/ErrorState.vue";
import LoadingState from "./components/common/LoadingState.vue";
import AppShell from "./components/research/AppShell.vue";
import ProgressTimeline from "./components/research/ProgressTimeline.vue";
import ReportBlock from "./components/research/ReportBlock.vue";
import ResearchForm from "./components/research/ResearchForm.vue";
import ResearchSidebar from "./components/research/ResearchSidebar.vue";
import TaskDetail from "./components/research/TaskDetail.vue";
import TaskList from "./components/research/TaskList.vue";

const {
  activeTaskId,
  canRetry,
  cancelResearch,
  completedTasks,
  copyNotePath,
  currentTask,
  error,
  form,
  goBack,
  hasWorkspaceContent,
  isExpanded,
  loading,
  logsCollapsed,
  progressLogs,
  reportHighlight,
  reportMarkdown,
  retryResearch,
  sourcesHighlight,
  startNewResearch,
  submitResearch,
  summaryHighlight,
  todoTasks,
  toolHighlight,
  totalTasks
} = useResearchWorkflow();
</script>

<style scoped>
.workspace-main {
  display: grid;
  align-content: start;
  gap: var(--space-4);
  min-width: 0;
  min-height: 100vh;
  padding: var(--space-5);
  overflow: auto;
}

.workspace-grid {
  display: grid;
  grid-template-columns: minmax(240px, 300px) minmax(0, 1fr);
  gap: var(--space-4);
  align-items: start;
}

@media (max-width: 1100px) {
  .workspace-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .workspace-main {
    padding: var(--space-3);
  }
}
</style>
