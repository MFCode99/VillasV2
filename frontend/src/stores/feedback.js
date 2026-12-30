import { defineStore } from 'pinia'

export const useFeedbackStore = defineStore('feedback', {
  state: () => ({ snackbar: false, message: '', color: 'success', confirmOpen: false, confirmTitle: '', confirmText: '', confirmLabel: 'Confirmar', cancelLabel: 'Cancelar', confirmDanger: false, resolver: null }),
  actions: {
    show(message, color = 'success') { this.message = message; this.color = color; this.snackbar = true },
    // Titles that start with a removing verb get the red button, labelled with that verb.
    confirm(text, title = 'Confirmar operação', { action = '', cancel = 'Cancelar' } = {}) {
      const verb = title.match(/^(Eliminar|Remover|Limpar|Reverter)\b/)?.[1]
      this.confirmDanger = Boolean(verb); this.confirmLabel = action || verb || 'Confirmar'; this.cancelLabel = cancel
      this.confirmTitle = title; this.confirmText = text; this.confirmOpen = true; return new Promise(resolve => { this.resolver = resolve })
    },
    answer(value) { this.confirmOpen = false; this.resolver?.(value); this.resolver = null }
  }
})
