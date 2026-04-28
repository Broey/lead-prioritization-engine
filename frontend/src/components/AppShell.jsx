export default function AppShell({ sidebar, children }) {
  return (
    <div className="app-frame">
      <aside className="sidebar-shell">{sidebar}</aside>
      <div className="main-shell">{children}</div>
    </div>
  );
}
