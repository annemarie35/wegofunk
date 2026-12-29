import { createApp } from 'vue'
// Polices servies par le site lui-même (Fontsource, licence SIL OFL) : aucun appel à un service tiers.
import '@fontsource/shrikhand'
import '@fontsource-variable/bricolage-grotesque'
import './style.css'
import App from './App.vue'
import { router } from './router'

createApp(App).use(router).mount('#app')
