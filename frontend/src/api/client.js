import axios from 'axios'

const BASE = '/api'

export async function fetchModels() {
  const { data } = await axios.get(`${BASE}/models`)
  return data
}

export async function fetchFormTypes() {
  const { data } = await axios.get(`${BASE}/form-types`)
  return data
}

export async function fetchGeminiModels() {
  const { data } = await axios.get(`${BASE}/gemini-models`)
  return data
}

export async function extractForm({ file, model, formType, geminiModel }) {
  const form = new FormData()
  form.append('image', file)
  form.append('model', model)
  form.append('form_type', formType)
  if (geminiModel) form.append('gemini_model', geminiModel)
  const { data } = await axios.post(`${BASE}/extract`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}
