import { useState, useEffect } from "react"
import { getClients, getStatistiques } from "../services/api"
import { getToken } from "../services/auth"

export function useClients(role) {
  const [clients, setClients] = useState([])
  const [statistiques, setStatistiques] = useState(null)
  const [loading, setLoading] = useState(true)

  const refreshStatistiques = () => {
    getStatistiques()
      .then(data => setStatistiques(data))
      .catch(err => console.error("Statistiques :", err))
  }

  useEffect(() => {
    if (!role || !getToken()) {
      setLoading(false)
      return
    }

    setLoading(true)
    Promise.all([getClients(), getStatistiques()])
      .then(([listeClients, stats]) => {
        setClients(listeClients)
        setStatistiques(stats)
      })
      .catch(err => console.error("Chargement :", err))
      .finally(() => setLoading(false))
  }, [role])

  return { clients, statistiques, loading, refreshStatistiques }
}