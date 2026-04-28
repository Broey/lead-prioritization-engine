export default function Sidebar({
  profile,
  setProfile,
  file,
  setFile,
  assumptions,
  setAssumptions,
  onScore,
  loading,
}) {
  function updateAssumption(key, value) {
    setAssumptions((current) => ({ ...current, [key]: value }));
  }

  const isConstruction = profile === "construction";

  return (
    <form className="sidebar" onSubmit={onScore}>
      <div>
        <div className="brand-mark">LPE</div>
        <p className="sidebar-caption">Lead cockpit input controls</p>
      </div>

      <section className="sidebar-section">
        <label className="field-label" htmlFor="lead-file">
          Upload lead list
        </label>
        <label className="file-picker" htmlFor="lead-file">
          <span className="file-picker-button">Choose file</span>
          <span className="file-picker-name">{file?.name || "No file selected"}</span>
        </label>
        <input
          key={file ? `file-${file.name}-${file.lastModified}` : "file-empty"}
          id="lead-file"
          className="file-input-native"
          type="file"
          accept=".csv,.xlsx"
          onChange={(event) => setFile(event.target.files?.[0] || null)}
        />
        <div className="file-status">
          {file ? `${file.name} selected. Click Score Batch to use this upload.` : "Upload a CSV or use the demo data."}
        </div>
      </section>

      <section className="sidebar-section">
        <label className="field-label" htmlFor="profile">
          ICP profile
        </label>
        <select id="profile" value={profile} onChange={(event) => setProfile(event.target.value)}>
          <option value="construction">Construction</option>
          <option value="saas">SaaS</option>
        </select>
      </section>

      <details className="sidebar-section assumptions">
        <summary>Business assumptions</summary>
        <div className="assumption-grid">
          <NumberField label="Prep minutes" value={assumptions.prep_minutes} onChange={(value) => updateAssumption("prep_minutes", value)} />
          <NumberField label="Call minutes" value={assumptions.call_minutes} onChange={(value) => updateAssumption("call_minutes", value)} />
          <NumberField label="Admin minutes" value={assumptions.admin_minutes} onChange={(value) => updateAssumption("admin_minutes", value)} />
          {isConstruction ? (
            <>
              <NumberField label="Project sq ft" value={assumptions.avg_sqft} onChange={(value) => updateAssumption("avg_sqft", value)} />
              <NumberField label="Price / sq ft" value={assumptions.price_per_sqft} step="0.25" onChange={(value) => updateAssumption("price_per_sqft", value)} />
            </>
          ) : (
            <NumberField label="Avg deal value" value={assumptions.avg_deal_value} step="1000" onChange={(value) => updateAssumption("avg_deal_value", value)} />
          )}
          <NumberField label="Win rate" value={assumptions.estimated_win_rate} step="0.01" max="1" onChange={(value) => updateAssumption("estimated_win_rate", value)} />
          <NumberField label="Batches / week" value={assumptions.estimated_batches_per_week} step="1" min="1" onChange={(value) => updateAssumption("estimated_batches_per_week", value)} />
        </div>
      </details>

      <button className="sidebar-submit" type="submit" disabled={loading}>
        {loading ? "Scoring..." : "Score Batch"}
      </button>
    </form>
  );
}

function NumberField({ label, value, onChange, step = "1", min = "0", max }) {
  return (
    <label className="number-field">
      <span>{label}</span>
      <input
        type="number"
        value={value ?? ""}
        min={min}
        max={max}
        step={step}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}
