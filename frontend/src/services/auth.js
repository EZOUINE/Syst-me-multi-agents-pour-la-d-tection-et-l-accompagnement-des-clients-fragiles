import axios from "axios"

const KEYCLOAK_URL = "http://localhost:8080"
const REALM = "awb"
const CLIENT_ID = "awb-frontend"

const TOKEN_URL = `${KEYCLOAK_URL}/realms/${REALM}/protocol/openid-connect/token`

// Connexion : envoie username/password a Keycloak, recupere le token
export const login = async (username, password) => {
  const params = new URLSearchParams()
  params.append("grant_type", "password")
  params.append("client_id", CLIENT_ID)
  params.append("username", username)
  params.append("password", password)

  const response = await axios.post(TOKEN_URL, params, {
    headers: { "Content-Type": "application/x-www-form-urlencoded" }
  })

  const token = response.data.access_token
  // Stocke le token en memoire (variable globale du module)
  setToken(token)
  return token
}

export const setToken = (token) => {
    sessionStorage.setItem("awb_token", token)
}

export const getToken = () => sessionStorage.getItem("awb_token")

export const logout = () => {
   sessionStorage.removeItem("awb_token")
}

// Decode le token pour extraire le role (sans verifier la signature, juste lire)
export const getRoleFromToken = (token) => {
  try {
    const payload = JSON.parse(atob(token.split(".")[1]))
    const roles = payload.realm_access?.roles || []
    if (roles.includes("admin")) return "admin"
    if (roles.includes("conseiller")) return "conseiller"
    return null
  } catch {
    return null
  }
}