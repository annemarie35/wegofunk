<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { fetchArticles, formatDate, photoUrl, type ArticlePage } from '../api'
import { toneOf } from '../tone'

const route = useRoute()
const router = useRouter()

const page = computed(() => {
  const n = Number(route.query.page ?? 1)
  return Number.isInteger(n) && n >= 1 ? n : 1
})
const data = ref<ArticlePage | null>(null)
const error = ref<string | null>(null)
const lastPage = computed(() =>
  data.value ? Math.max(1, Math.ceil(data.value.total / data.value.pageSize)) : 1,
)
const total = computed(() => data.value?.total.toLocaleString('fr-FR') ?? '')

watch(
  page,
  async (p, _old, onCleanup) => {
    // Si l'utilisateur change de page avant la réponse, celle-ci est ignorée.
    let stale = false
    onCleanup(() => (stale = true))
    error.value = null
    document.title = p === 1 ? 'Wegofunk' : `Page ${p} · Wegofunk`
    try {
      const result = await fetchArticles(p)
      if (!stale) data.value = result
    } catch (e) {
      if (!stale) error.value = e instanceof Error ? e.message : String(e)
    }
  },
  { immediate: true },
)

const goTo = (p: number) => router.push({ query: p === 1 ? {} : { page: String(p) } })
</script>

<template>
  <section>
    <p v-if="error" class="error">Les articles ne se chargent pas : {{ error }}. Vérifiez que l'API tourne (pnpm dev).</p>
    <p v-else-if="!data" class="loading">Chargement des articles…</p>
    <template v-else>
      <p class="count">{{ total }} articles à lire</p>
      <ul class="articles">
        <li v-for="a in data.items" :key="a.number">
          <RouterLink :to="{ name: 'article', params: { number: a.number } }" class="card">
            <img v-if="photoUrl(a.articlePhoto)" :src="photoUrl(a.articlePhoto)!" alt="" loading="lazy" />
            <div>
              <p class="meta">
                <span v-if="a.sectionTitle" class="sticker" :data-tone="toneOf(a.sectionTitle)">{{ a.sectionTitle }}</span>
                <time v-if="a.pubDate" :datetime="a.pubDate">{{ formatDate(a.pubDate) }}</time>
              </p>
              <h2>{{ a.title }}</h2>
              <p v-if="a.leadin" class="leadin">{{ a.leadin }}</p>
            </div>
          </RouterLink>
        </li>
      </ul>
      <nav class="pager" aria-label="Pages d'articles">
        <button class="button" :disabled="page <= 1" @click="goTo(page - 1)">Plus récents</button>
        <span>Page {{ page }} sur {{ lastPage }}</span>
        <button class="button" :disabled="page >= lastPage" @click="goTo(page + 1)">Plus anciens</button>
      </nav>
    </template>
  </section>
</template>
