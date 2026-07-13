import axios from "axios"
import { getToken } from "./auth"

const api = axios.create({
  baseURL: "http://localhost:8000",
  timeout: 10000
})

// Intercepteur : ajoute le token a chaque requete automatiquement
api.interceptors.request.use((config) => {
  const token = getToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export const getClients = () =>
  api.get("/clients").then(res => res.data)

export const getStatistiques = () =>
  api.get("/statistiques").then(res => res.data)

export const analyserClient = (clientId, conseiller) =>
  api.post(`/analyser/${clientId}`, null, {
    params: { conseiller_nom: conseiller },
    timeout: 120000
  }).then(res => res.data)

export const getHistoriqueTous = () =>
  api.get("/historique_tous").then(res => res.data)

export const validerMail = (data) =>
  api.post("/valider", data, { timeout: 120000 }).then(res => res.data)