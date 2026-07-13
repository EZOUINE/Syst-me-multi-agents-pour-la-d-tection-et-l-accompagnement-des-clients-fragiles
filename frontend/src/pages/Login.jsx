import { useState } from "react"
import { login, getRoleFromToken } from "../services/auth"
import "./Login.css"

function Login({ onLoginSuccess }) {
  const [identifiant, setIdentifiant] = useState("")
  const [motDePasse, setMotDePasse] = useState("")
  const [afficherMdp, setAfficherMdp] = useState(false)
  const [erreur, setErreur] = useState("")
  const [enCours, setEnCours] = useState(false)

  const seConnecter = async () => {
    setErreur("")
    if (!identifiant.trim() || !motDePasse.trim()) {
      setErreur("Saisissez votre identifiant et votre mot de passe.")
      return
    }
    setEnCours(true)
    try {
      const token = await login(identifiant, motDePasse)
      const role = getRoleFromToken(token)
      if (!role) {
        setErreur("Aucun rôle n'est associé a ce compte. Contactez l'administrateur.")
        setEnCours(false)
        return
      }
      onLoginSuccess(role)
    } catch {
      setErreur("Identifiant ou mot de passe incorrect.")
      setEnCours(false)
    }
  }

  const surTouche = (e) => {
    if (e.key === "Enter") seConnecter()
  }

  return (
    <div className="login-page">
      <div className="login-fond"></div>
      <div className="login-voile"></div>

      <div className="login-carte">
        <div className="login-marque">
          <img src="/awb-logo.png" alt="" />
          <span>Attijariwafa Bank</span>
        </div>

        <h1 className="login-titre">Connexion</h1>
        <p className="login-intro">
          Système de détection des clients fragiles.
          Saisissez vos identifiants pour accéder à votre espace.
        </p>

        {erreur && <div className="login-erreur">{erreur}</div>}

        <div className="champ">
          <label htmlFor="identifiant">Identifiant</label>
          <input
            id="identifiant"
            type="text"
            value={identifiant}
            onChange={e => setIdentifiant(e.target.value)}
            onKeyDown={surTouche}
            placeholder="prenom.nom"
            autoComplete="username"
          />
        </div>

        <div className="champ champ-mdp">
          <label htmlFor="motdepasse">Mot de passe</label>
          <input
            id="motdepasse"
            type={afficherMdp ? "text" : "password"}
            value={motDePasse}
            onChange={e => setMotDePasse(e.target.value)}
            onKeyDown={surTouche}
            placeholder="••••••••"
            autoComplete="current-password"
          />
          <button
            type="button"
            className="oeil"
            onClick={() => setAfficherMdp(!afficherMdp)}
            aria-label={afficherMdp ? "Masquer le mot de passe" : "Afficher le mot de passe"}
          >
            {afficherMdp ? "○" : "●"}
          </button>
        </div>

        <button
          className="btn-connexion"
          onClick={seConnecter}
          disabled={enCours}
        >
          {enCours ? "Connexion en cours" : "Se connecter"}
        </button>

        <div className="login-pied">
          Authentification sécurisée par Keycloak
        </div>
      </div>
    </div>
  )
}

export default Login