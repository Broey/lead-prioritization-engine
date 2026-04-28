export default function Header({ source, loading }) {
  const status = loading ? "Scoring batch" : source?.status || "Demo data active";
  return (
    <header className="header">
      <div>
        <span className="eyebrow">Lead Cockpit</span>
        <h1>Lead Prioritization Engine</h1>
        <p>Sort inbound leads, route sales-qualified opportunities, and flag leads that need more review.</p>
        <span className="source-line">{source?.label || "Loading demo data..."}</span>
      </div>
      <span className={`status-pill ${source?.using_demo_data === false ? "live" : "demo"}`}>{status}</span>
    </header>
  );
}
