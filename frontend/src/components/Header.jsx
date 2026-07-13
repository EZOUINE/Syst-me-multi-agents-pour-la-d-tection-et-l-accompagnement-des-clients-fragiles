import "./Header.css"

function Header({ role, onDeconnexion }) {
  return (
    <header className="header">
      <div className="header-content">
        <div className="header-left">
          <img src="/awb-logo.png" alt="" className="header-logo" />
          <div>
            <h1>Attijariwafa Bank</h1>
            <p>Système de détection des clients fragiles</p>
          </div>
        </div>
        <div className="header-right">
          <span className={`role-badge ${role === "admin" ? "admin-badge" : "conseiller-badge"}`}>
            {role === "admin" ? "Administrateur" : "Conseiller"}
          </span>
          <button className="btn-deconnexion" onClick={onDeconnexion}>
            Déconnexion
          </button>
        </div>
      </div>
    </header>
  )
}

export default Header