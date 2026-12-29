<script setup lang="ts">
import { RUBRICS } from './rubrics'
</script>

<template>
  <header class="site-header">
    <RouterLink to="/" class="logo">Wegofunk</RouterLink>
    <p class="tagline">Le magazine funk, soul et groove, de 2000 à 2014. Toutes les chroniques, interviews et news, en archive.</p>
  </header>
  <!--
    La ligne de rubriques, comme le bas de la bannière historique. Elle est répétée pour remplir la largeur
    et coupée au bord de l'écran ; la copie est cachée aux lecteurs d'écran.
    Les rubriques ne sont pas encore des liens : les pages de rubrique restent à faire.
  -->
  <div class="rubrics">
    <ul aria-label="Rubriques du magazine">
      <li v-for="r in RUBRICS" :key="r.number" :data-tone="r.tone">{{ r.label }}</li>
    </ul>
    <ul aria-hidden="true">
      <li v-for="r in RUBRICS" :key="r.number" :data-tone="r.tone">{{ r.label }}</li>
    </ul>
  </div>
  <main>
    <RouterView />
  </main>
</template>
