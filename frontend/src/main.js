import { createApp } from 'vue'
import { createPinia } from 'pinia'
import '@fontsource-variable/figtree/wght.css'
import App from './App.vue'
import DialogHead from './components/DialogHead.vue'
import router from './router'
import vuetify from './plugins/vuetify'
import { displayRef } from './utils/reference'
import './styles.css'

if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('/sw.js', { scope: '/' })
    .then(() => window.dispatchEvent(new CustomEvent('villas:pwa-ready')))
    .catch(() => { /* The portal remains usable online if registration is unavailable. */ })
}

const app = createApp(App)
app.config.globalProperties.$displayRef = displayRef
app.component('DialogHead', DialogHead)
app.use(createPinia()).use(router).use(vuetify).mount('#app')
