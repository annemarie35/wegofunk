<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { fetchArticles, formatDate, photoUrl, type ArticlePage } from '../api'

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

watch(
  page,
  async (p) => {
    error.value = null
    try {
      data.value = await fetchArticles(p)
    } catch (e) {
      error.value = e instanceof Error ? e.message : String(e)
    }
  },
  { immediate: true },
)

const goTo = (p: number) => router.push({ query: p === 1 ? {} : { page: String(p) } })
</script>

<template>
  <section>
    <p v-if="error" class="error">Impossible de charger les articles : {{ error }}</p>
    <p v-else-if="!data">Chargement…</p>
    <template v-else>
      <p class="count">{{ data.total }} articles</p>
      <ul class="articles">
        <li v-for="a in data.items" :key="a.number">
          <RouterLink :to="{ name: 'article', params: { number: a.number } }" class="card">
            <img v-if="photoUrl(a.articlePhoto)" :src="photoUrl(a.articlePhoto)!" alt="" loading="lazy" />
            <div>
              <p class="meta">{{ a.sectionTitle }} · {{ formatDate(a.pubDate) }}</p>
              <h2>{{ a.title }}</h2>
              <p v-if="a.leadin" class="leadin">{{ a.leadin }}</p>
            </div>
          </RouterLink>
        </li>
      </ul>
      <nav class="pager">
        <button :disabled="page <= 1" @click="goTo(page - 1)">← Plus récents</button>
        <span>Page {{ page }} / {{ lastPage }}</span>
        <button :disabled="page >= lastPage" @click="goTo(page + 1)">Plus anciens →</button>
      </nav>
    </template>
  </section>
</template>
