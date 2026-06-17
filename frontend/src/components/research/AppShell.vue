<template>
  <main class="app-shell" :class="{ expanded }">
    <div class="shell-backdrop" aria-hidden="true"></div>
    <div class="shell-content" :class="expanded ? 'workspace' : 'centered'">
      <slot />
    </div>
  </main>
</template>

<script setup lang="ts">
defineProps<{
  expanded: boolean;
}>();
</script>

<style scoped>
.app-shell {
  position: relative;
  min-height: 100vh;
  overflow: hidden;
  background:
    linear-gradient(180deg, rgba(248, 250, 252, 0.92), rgba(226, 232, 240, 0.72)),
    var(--color-bg);
  color: var(--color-text);
}

.app-shell.expanded {
  overflow: auto;
}

.shell-backdrop {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background:
    radial-gradient(circle at 12% 8%, rgba(37, 99, 235, 0.12), transparent 28%),
    radial-gradient(circle at 90% 0%, rgba(20, 184, 166, 0.1), transparent 24%);
}

.shell-content {
  position: relative;
  z-index: 1;
  width: 100%;
}

.centered {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: var(--space-8) var(--space-4);
}

.workspace {
  min-height: 100vh;
  display: grid;
  grid-template-columns: minmax(280px, 360px) minmax(0, 1fr);
  align-items: stretch;
}

@media (max-width: 900px) {
  .workspace {
    display: flex;
    flex-direction: column;
  }
}
</style>
