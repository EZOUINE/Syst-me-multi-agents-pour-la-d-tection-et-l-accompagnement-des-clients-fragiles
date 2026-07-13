import {useState} from "react"
import Login from "./pages/Login"
import Dashboard from "./pages/Dashboard"
import ListeClients from "./pages/ListeClients"
import ResultatAnalyse from "./pages/ResultatAnalyse"
import VueConseiller from "./pages/VueConseiller"
import {analyserClient } from "./services/api"
import {useClients} from "./hooks/useClients" 
import Layout from "./components/Layout"
import "./App.css"
import { logout } from "./services/auth"

function App() {
  const [role, setRole] = useState(null)
  const [resultat, setResultat] = useState(null)
  const [loading, setLoading] = useState(false)
  const [activeTab, setActiveTab] = useState("dashboard")
  const {clients, statistiques,loading: chargementDonnees, refreshStatistiques} = useClients(role)
  const handleAnalyser = async (clientId) => {
    setLoading(true)
    setActiveTab("resultat")
    try {
      const data = await analyserClient(clientId, "Conseiller AWB")
      setResultat(data)
      refreshStatistiques()
    } catch (error) {
      console.error("Erreur analyse:", error)
    } finally {
      setLoading(false)
    }
  }

  if (!role) return <Login onLoginSuccess={setRole} />

  if (role === "admin") {
    return (
      <Layout
        role={role}
        onDeconnexion={() => { logout(); setRole(null); }}
        activeTab={activeTab}
        onTabChange={setActiveTab}
        showResultat={!!resultat}
      >
        {activeTab === "dashboard" && <Dashboard statistiques={statistiques} />}
        {activeTab === "clients" && (
          <ListeClients clients={clients} onAnalyser={handleAnalyser} loading={loading} />
        )}
        {activeTab === "resultat" && (
          <ResultatAnalyse resultat={resultat} loading={loading} />
        )}
      </Layout>
    )
  }

  if (role === "conseiller") {
    return (
      <Layout role={role} onDeconnexion={() => setRole(null)}>
        <VueConseiller clients={clients} />
      </Layout>
    )
  }
}

export default App