<script setup>
// Shared heading for every dialog: optional small line, title, subtitle and close button.
defineProps({ kicker: { type: String, default: '' }, subtitle: { type: String, default: '' }, disabled: Boolean })
defineEmits(['close'])
</script>

<template>
  <header class="dialog-head">
    <div class="dialog-head-copy">
      <span v-if="kicker" class="dialog-head-kicker">{{ kicker }}</span>
      <h2><slot /></h2>
      <p v-if="subtitle">{{ subtitle }}</p>
    </div>
    <slot name="extra" />
    <v-btn icon="mdi-close" variant="tonal" class="dialog-head-close" aria-label="Fechar" :disabled="disabled" @click="$emit('close')" />
  </header>
</template>

<style scoped>
.dialog-head { align-items: center; border-bottom: 1px solid rgba(var(--v-theme-on-surface), .09); display: flex; flex: 0 0 auto; gap: 16px; padding: 18px 18px 18px 28px; }
.dialog-head-copy { flex: 1 1 auto; min-width: 0; }
.dialog-head h2 { font-size: 1.35rem; font-weight: 700; letter-spacing: -.015em; line-height: 1.25; margin: 0; overflow-wrap: anywhere; }
.dialog-head p { color: rgba(var(--v-theme-on-surface), .66); font-size: .92rem; line-height: 1.45; margin: 4px 0 0; }
.dialog-head-kicker { color: rgba(var(--v-theme-on-surface), .66); display: block; font-size: .85rem; margin-bottom: 2px; }
.dialog-head-close { flex: 0 0 auto; }
</style>
