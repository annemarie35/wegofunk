<script setup lang="ts">
import { ref, watch } from 'vue'
import { fetchArticle, formatDate, NotFoundError, type Article } from '../api'
import { toneOf } from '../tone'

const props = defineProps<{ number: string }>()

const article = ref<Article | null>(null)
const error = ref<string | null>(null)

watch(
  () => props.number,
  async (n, _old, onCleanup) => {
    // Si l'utilisateur change d'article avant la réponse, celle-ci est ignorée.
    let stale = false
    onCleanup(() => (stale = true))
    article.value = null
    error.value = null
    document.title = 'Wegofunk'
    try {
      const result = await fetchArticle(Number(n))
      if (stale) return
      article.value = result
      document.title = `${result.title ?? 'Article'} · Wegofunk`
    } catch (e) {
      if (stale) return
      const notFound = e instanceof NotFoundError
      error.value = notFound
        ? "Cet article n'existe pas ou n'est pas publié. Revenez à la liste pour en choisir un autre."
        : String(e)
      document.title = `${notFound ? 'Article introuvable' : 'Erreur'} · Wegofunk`
    }
  },
  { immediate: true },
)
</script>

<template>
  <div>
    <RouterLink to="/" class="button secondary back">Tous les articles</RouterLink>
    <p v-if="error" class="error">{{ error }}</p>
    <p v-else-if="!article" class="loading">Chargement de l'article…</p>
    <article v-else class="sheet">
      <p class="meta">
        <span v-if="article.sectionTitle" class="sticker" :data-tone="toneOf(article.sectionTitle)">{{ article.sectionTitle }}</span>
        <span v-if="article.folderTitle" class="sticker" data-tone="3">Dossier {{ article.folderTitle }}</span>
        <time v-if="article.pubDate" :datetime="article.pubDate">{{ formatDate(article.pubDate) }}</time>
        <span v-if="article.author">par {{ article.author }}</span>
      </p>
      <h1>{{ article.title }}</h1>
      <p v-if="article.subtitle" class="subtitle">{{ article.subtitle }}</p>
      <p v-if="article.leadin" class="leadin">{{ article.leadin }}</p>
      <!--
        HTML de Wmaker affiché tel quel, sans nettoyage : choix provisoire.
        Voir plans/nettoyage-html-articles.md avant de mettre ce site en ligne.
      -->
      <div v-if="article.bodyHtml" class="body" v-html="article.bodyHtml"></div>
      <p v-else class="empty">Le texte de cet article manque dans les sauvegardes de Wmaker.</p>
      <ul v-if="article.tags.length" class="tags" aria-label="Tags">
        <li v-for="t in article.tags" :key="t" class="sticker" :data-tone="toneOf(t)">{{ t }}</li>
      </ul>
      <p v-if="article.url" class="source">
        <a :href="article.url" rel="noopener" target="_blank">Voir l'article sur wegofunk.com</a>
      </p>
    </article>
  </div>
</template>
