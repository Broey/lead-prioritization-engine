export default function ExportPanel({ onExportCsv, disabled }) {
  return (
    <button className="secondary-action" type="button" onClick={onExportCsv} disabled={disabled}>
      Export Scored CSV
    </button>
  );
}
