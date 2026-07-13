import Header from "./Header"
import NavBar from "./NavBar"

function Layout({ role, onDeconnexion, activeTab, onTabChange, showResultat, children }) {
  return (
    <div className={`app espace-${role}`}>
      <Header role={role} onDeconnexion={onDeconnexion} />
      {role === "admin" && (
        <NavBar
          activeTab={activeTab}
          onTabChange={onTabChange}
          showResultat={showResultat}
        />
      )}
      <main className="main">
        {children}
      </main>
    </div>
  )
}

export default Layout