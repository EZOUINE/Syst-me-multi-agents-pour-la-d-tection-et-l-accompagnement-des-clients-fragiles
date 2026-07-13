import "./NavBar.css"

function NavBar({ activeTab, onTabChange, showResultat }) {
  return (
    <nav className="nav">
      <button
        className={activeTab === "dashboard" ? "active" : ""}
        onClick={() => onTabChange("dashboard")}
      >
        Tableau de bord
      </button>
      <button
        className={activeTab === "clients" ? "active" : ""}
        onClick={() => onTabChange("clients")}
      >
        Clients
      </button>
      {showResultat && (
        <button
          className={activeTab === "resultat" ? "active" : ""}
          onClick={() => onTabChange("resultat")}
        >
          Résultat
        </button>
      )}
    </nav>
  )
}

export default NavBar