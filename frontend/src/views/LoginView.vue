<script setup>
import { reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useFeedbackStore } from '../stores/feedback'
import { api, errorMessage } from '../services/api'
import BrandLogo from '../components/BrandLogo.vue'

const auth = useAuthStore(); const feedback = useFeedbackStore(); const route = useRoute()
const form = reactive({ username: '', password: '' }); const visible = ref(false); const loading = ref(false)
async function submit() {
  if (loading.value) return
  loading.value = true
  try {
    await auth.login(form)
    const { data } = await api.get('/session', { headers: { 'Cache-Control': 'no-cache' } })
    if (!data.authenticated || !data.user) throw new Error('O iPhone não guardou a sessão. Feche o modo privado e permita cookies para este site.')
    auth.user = data.user
    const requested = typeof route.query.next === 'string' && route.query.next.startsWith('/') ? route.query.next : '/'
    window.location.replace(requested)
  } catch (error) {
    feedback.show(errorMessage(error), 'error')
    loading.value = false
  }
}
</script>
<template>
  <div class="login-shell">
    <aside class="login-brand">
      <BrandLogo class="login-watermark" :word="false" aria-hidden="true" />
      <BrandLogo class="login-logo" :mark="false" />
      <p>Portal de encomendas</p>
    </aside>
    <main class="login-panel">
      <v-form class="login-form" @submit.prevent="submit">
        <h1>Entrar</h1>
        <p>Use os dados de acesso que lhe foram enviados.</p>
        <v-text-field v-model.trim="form.username" label="Utilizador" prepend-inner-icon="mdi-account-outline" autocomplete="username" autocapitalize="none" required />
        <v-text-field v-model="form.password" label="Password" prepend-inner-icon="mdi-lock-outline" :type="visible ? 'text' : 'password'" :append-inner-icon="visible ? 'mdi-eye-off' : 'mdi-eye'" autocomplete="current-password" required @click:append-inner="visible = !visible" />
        <v-btn type="submit" color="primary" block size="x-large" class="login-submit" :loading="loading">Entrar</v-btn>
      </v-form>
    </main>
  </div>
</template>

<style scoped>
.login-shell { background: rgb(var(--v-theme-surface)); display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr); min-height: 100dvh; }
.login-brand { background: #1d4651; color: #fff; display: flex; flex-direction: column; justify-content: flex-end; overflow: hidden; padding: clamp(32px, 5vw, 64px); position: relative; }
.login-logo { --brand-word: min(400px, 100%); position: relative; width: 100%; }
.login-brand p { color: #e6c3ab; font-size: 1.1rem; margin: 18px 0 0; position: relative; }
.login-watermark { --brand-mark: min(104vh, 62vw); left: 50%; position: absolute; top: 38%; transform: translate(-50%, -50%); }
.login-watermark :deep(path) { opacity: .16; }
.login-watermark :deep(path:last-child) { opacity: .1; }
.login-panel { display: grid; padding: 32px clamp(28px, 6vw, 88px); place-items: center; }
.login-form { display: grid; gap: 8px; max-width: 400px; width: 100%; }
.login-form h1 { font-size: 2.25rem; font-weight: 700; letter-spacing: -.03em; line-height: 1.1; }
.login-form p { color: rgba(var(--v-theme-on-surface), .7); margin: 4px 0 22px; }
.login-form :deep(.v-field) { min-height: 58px; }
.login-submit { letter-spacing: 0; margin-top: 10px; min-height: 56px; text-transform: none; }
@media (orientation: portrait), (max-width: 760px) {
  .login-shell { grid-template-columns: 1fr; grid-template-rows: minmax(210px, 36dvh) 1fr; }
  .login-brand { align-items: center; padding-top: calc(32px + env(safe-area-inset-top)); text-align: center; }
  .login-logo { --brand-word: min(380px, 84%); justify-content: center; }
  .login-watermark { --brand-mark: max(500px, 72vw); top: 24%; }
  .login-panel { align-items: start; padding-top: clamp(32px, 7vh, 88px); }
}
</style>
