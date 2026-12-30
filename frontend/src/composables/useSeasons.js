import { ref } from 'vue'
import { api } from '../services/api'

// Shared by the catalogue, its filters and the product forms.
const seasons = ref([])

export function useSeasons() {
  async function loadSeasons() { seasons.value = (await api.get('/catalog/seasons')).data.seasons }
  return { seasons, loadSeasons }
}
