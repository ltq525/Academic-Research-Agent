<template>
  <div class="markdown-renderer" v-html="renderedHtml"></div>
</template>

<script setup lang="ts">
import MarkdownIt from "markdown-it";
import { computed } from "vue";

const props = defineProps<{
  content: string;
}>();

const markdown = new MarkdownIt({
  breaks: true,
  html: false,
  linkify: true,
  typographer: true
});

const defaultLinkOpen =
  markdown.renderer.rules.link_open ??
  ((tokens, idx, options, _env, self) => self.renderToken(tokens, idx, options));

markdown.renderer.rules.link_open = (tokens, idx, options, env, self) => {
  const token = tokens[idx];
  const targetIndex = token.attrIndex("target");
  const relIndex = token.attrIndex("rel");

  if (targetIndex < 0) {
    token.attrPush(["target", "_blank"]);
  } else {
    token.attrs![targetIndex][1] = "_blank";
  }

  if (relIndex < 0) {
    token.attrPush(["rel", "noopener noreferrer"]);
  } else {
    token.attrs![relIndex][1] = "noopener noreferrer";
  }

  return defaultLinkOpen(tokens, idx, options, env, self);
};

const renderedHtml = computed(() => markdown.render(props.content || ""));
</script>

<style scoped>
.markdown-renderer {
  max-height: 68vh;
  overflow: auto;
  padding: var(--space-4);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface-muted);
  color: var(--color-text);
  line-height: 1.75;
}

.markdown-renderer :deep(*) {
  overflow-wrap: anywhere;
}

.markdown-renderer :deep(h1),
.markdown-renderer :deep(h2),
.markdown-renderer :deep(h3),
.markdown-renderer :deep(h4) {
  margin: 1.15em 0 0.55em;
  color: var(--color-text);
  line-height: 1.28;
}

.markdown-renderer :deep(h1:first-child),
.markdown-renderer :deep(h2:first-child),
.markdown-renderer :deep(h3:first-child),
.markdown-renderer :deep(h4:first-child),
.markdown-renderer :deep(p:first-child) {
  margin-top: 0;
}

.markdown-renderer :deep(h1) {
  font-size: 24px;
}

.markdown-renderer :deep(h2) {
  font-size: 20px;
}

.markdown-renderer :deep(h3) {
  font-size: 17px;
}

.markdown-renderer :deep(p),
.markdown-renderer :deep(ul),
.markdown-renderer :deep(ol),
.markdown-renderer :deep(blockquote),
.markdown-renderer :deep(pre),
.markdown-renderer :deep(table) {
  margin: 0 0 var(--space-4);
}

.markdown-renderer :deep(ul),
.markdown-renderer :deep(ol) {
  padding-left: 1.4rem;
}

.markdown-renderer :deep(li + li) {
  margin-top: var(--space-1);
}

.markdown-renderer :deep(a) {
  color: var(--color-primary);
  font-weight: 700;
  text-decoration: none;
}

.markdown-renderer :deep(a:hover) {
  text-decoration: underline;
}

.markdown-renderer :deep(code) {
  padding: 2px 5px;
  border-radius: 6px;
  background: rgba(15, 23, 42, 0.08);
  font-family:
    "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
  font-size: 0.92em;
}

.markdown-renderer :deep(pre) {
  overflow: auto;
  padding: var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: #0f172a;
  color: #e2e8f0;
}

.markdown-renderer :deep(pre code) {
  padding: 0;
  background: transparent;
  color: inherit;
}

.markdown-renderer :deep(blockquote) {
  padding: var(--space-2) var(--space-4);
  border-left: 3px solid var(--color-primary);
  border-radius: var(--radius-sm);
  background: rgba(37, 99, 235, 0.06);
  color: var(--color-text-muted);
}

.markdown-renderer :deep(table) {
  width: 100%;
  border-collapse: collapse;
  display: block;
  overflow-x: auto;
}

.markdown-renderer :deep(th),
.markdown-renderer :deep(td) {
  padding: var(--space-2);
  border: 1px solid var(--color-border);
  text-align: left;
  vertical-align: top;
}

.markdown-renderer :deep(th) {
  background: #eef2ff;
}

.markdown-renderer :deep(hr) {
  border: 0;
  border-top: 1px solid var(--color-border);
  margin: var(--space-5) 0;
}
</style>
