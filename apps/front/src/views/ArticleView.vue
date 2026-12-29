<script setup lang="ts">
import { ref, watch } from 'vue'
import { fetchArticle, formatDate, NotFoundError, type Article } from '../api'

const props = defineProps<{ number: string }>()

const article = ref<Article | null>(null)
const error = ref<string | null>(null)

watch(
  () => props.number,
  async (n) => {
    article.value = null
    error.value = null
    try {
      article.value = await fetchArticle(Number(n))
      document.title = `${article.value.title ?? 'Article'} · Wegofunk`
    } catch (e) {
      error.value = e instanceof NotFoundError ? 'Cet article est introuvable.' : String(e)
    }
  },
  { immediate: true },
)
</script>

<template>
  <article>
    <RouterLink to="/" class="back">← Tous les articles</RouterLink>
    <p v-if="error" class="error">{{ error }}</p>
    <p v-else-if="!article">Chargement…</p>
    <template v-else>
      <p class="meta">
        {{ article.sectionTitle }}<template v-if="article.folderTitle"> · {{ article.folderTitle }}</template>
        · {{ formatDate(article.pubDate) }}<template v-if="article.author"> · {{ article.author }}</template>
      </p>
      <h1>{{ article.title }}</h1>
      <p v-if="article.subtitle" class="subtitle">{{ article.subtitle }}</p>
      <p v-if="article.leadin" class="leadin">{{ article.leadin }}</p>
      <!--
        HTML de Wmaker affiché tel quel, sans nettoyage : choix provisoire.
        Voir plans/nettoyage-html-articles.md avant de mettre ce site en ligne.
      -->
      <div v-if="article.bodyHtml" class="body" v-html="article.bodyHtml"></div>
      <p v-else class="empty">Le corps de cet article n'a pas été retrouvé dans les exports.</p>
      <ul v-if="article.tags.length" class="tags">
        <li v-for="t in article.tags" :key="t">{{ t }}</li>
      </ul>
      <p v-if="article.url" class="source">
        <a :href="article.url" rel="noopener" target="_blank">Voir sur le site d'origine</a>
      </p>
    </template>
  </article>
</template>
