<script setup>
import { computed, onMounted, ref } from 'vue'
import { api, errorMessage } from '../services/api'
import { useAuthStore } from '../stores/auth'
import { useFeedbackStore } from '../stores/feedback'
import { useSeasons } from '../composables/useSeasons'

const props = defineProps({
  modelValue: { type: String, default: null },
  filter: { type: Boolean, default: false }, // adds "Todas as estações"
})
const emit = defineEmits(['update:modelValue'])
const auth = useAuthStore()
const feedback = useFeedbackStore()
const { seasons, loadSeasons } = useSeasons()
const menu = ref(false)
const dialog = ref(false)
const label = ref('')
const saving = ref(false)
const items = computed(() => [...(props.filter ? [{ label: 'Todas as estações', value: null }] : []), ...seasons.value])
const custom = computed(() => seasons.value.filter(item => item.custom))

function openDialog() { menu.value = false; label.value = ''; dialog.value = true }
async function addSeason() {
  if (!label.value.trim() || saving.value) return
  saving.value = true
  try {
    const { data } = await api.post('/admin/seasons', { label: label.value.trim() })
    seasons.value = data.seasons
    if (!props.filter) emit('update:modelValue', data.season.value)
    dialog.value = false
    feedback.show('Estação adicionada.')
  } catch (error) {
    feedback.show(errorMessage(error), 'error')
  } finally {
    saving.value = false
  }
}
async function removeSeason(season) {
  if (saving.value) return
  saving.value = true
  try {
    seasons.value = (await api.delete(`/admin/seasons/${encodeURIComponent(season.value)}`)).data.seasons
    if (props.modelValue === season.value) emit('update:modelValue', props.filter ? null : 'ambos')
    feedback.show('Estação eliminada.')
  } catch (error) {
    feedback.show(errorMessage(error), 'error')
  } finally {
    saving.value = false
  }
}
onMounted(() => loadSeasons().catch(error => feedback.show(errorMessage(error), 'error')))
</script>

<template>
  <v-select v-model:menu="menu" :model-value="modelValue" label="Estação" :items="items" item-title="label" item-value="value" @update:model-value="emit('update:modelValue', $event)">
    <template v-if="auth.isAdmin" #append-item>
      <div class="season-add"><v-divider class="mb-1" />
      <v-list-item prepend-icon="mdi-plus" title="Adicionar nova estação" base-color="primary" @click="openDialog" /></div>
    </template>
  </v-select>
  <v-dialog v-model="dialog" max-width="460">
    <v-card>
      <DialogHead subtitle="Fica disponível nos produtos e nos filtros de todos os catálogos." @close="dialog = false">Nova estação</DialogHead>
      <v-card-text>
        <v-text-field v-model="label" autofocus label="Nome" placeholder="Por exemplo, Natal" maxlength="40" counter @keydown.enter.prevent="addSeason" />
        <template v-if="custom.length">
          <div class="form-section mt-2">Estações adicionadas</div>
          <v-list class="py-0">
            <v-list-item v-for="season in custom" :key="season.value" :title="season.label" class="px-0">
              <template #append><v-btn icon="mdi-delete-outline" variant="text" color="error" :disabled="saving" :aria-label="`Eliminar ${season.label}`" @click="removeSeason(season)" /></template>
            </v-list-item>
          </v-list>
        </template>
      </v-card-text>
      <v-card-actions><v-spacer /><v-btn variant="text" @click="dialog = false">Cancelar</v-btn><v-btn color="primary" variant="flat" :loading="saving" :disabled="!label.trim()" @click="addSeason">Adicionar</v-btn></v-card-actions>
    </v-card>
  </v-dialog>
</template>

<style scoped>
/* Always visible, however many seasons the list has. */
.season-add { background: rgb(var(--v-theme-surface)); bottom: -8px; margin-top: 6px; padding-bottom: 6px; position: sticky; z-index: 1; }
</style>
