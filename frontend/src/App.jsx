import { useEffect, useMemo, useState } from "react";
import { generateCallPlan, getDemo, scoreBatch } from "./api";
import AppShell from "./components/AppShell.jsx";
import AuditRouting from "./components/AuditRouting.jsx";
import CallPlan from "./components/CallPlan.jsx";
import CallQueue from "./components/CallQueue.jsx";
import CommandStrip from "./components/CommandStrip.jsx";
import Header from "./components/Header.jsx";
import Sidebar from "./components/Sidebar.jsx";
import { normalizeScorePayload } from "./utils/scorePayload.js";
import WorkflowTabs from "./components/WorkflowTabs.jsx";

const DEFAULT_ASSUMPTIONS = {
  prep_minutes: 5,
  call_minutes: 20,
  admin_minutes: 10,
  avg_sqft: 10000,
  price_per_sqft: 1,
  avg_deal_value: 25000,
  estimated_win_rate: 0.2,
  estimated_batches_per_week: 1,
};

export default function App() {
  const [profile, setProfile] = useState("construction");
  const [file, setFile] = useState(null);
  const [assumptions, setAssumptions] = useState(DEFAULT_ASSUMPTIONS);
  const [data, setData] = useState(null);
  const [callPlan, setCallPlan] = useState(null);
  const [activeTab, setActiveTab] = useState("call-now");
  const [selectedImmediateId, setSelectedImmediateId] = useState(null);
  const [selectedFutureId, setSelectedFutureId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let ignore = false;
    setLoading(true);
    setError("");
    setCallPlan(null);
    setData(null);
    setActiveTab("call-now");
    setSelectedImmediateId(null);
    setSelectedFutureId(null);
    getDemo(profile)
      .then((payload) => {
        if (ignore) return;
        const normalized = normalizeScorePayload(payload);
        setData(normalized);
        setAssumptions((current) => ({ ...current, ...normalized.assumptions }));
        setSelectedImmediateId(normalized.call_now?.[0]?.id ?? null);
        setSelectedFutureId(normalized.future_follow_up?.[0]?.id ?? null);
      })
      .catch((err) => {
        if (!ignore) setError(err.message);
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });
    return () => {
      ignore = true;
    };
  }, [profile]);

  const selectedImmediate = useMemo(() => {
    return data?.call_now?.find((lead) => lead.id === selectedImmediateId) || data?.call_now?.[0] || null;
  }, [data, selectedImmediateId]);

  const selectedFuture = useMemo(() => {
    return data?.future_follow_up?.find((lead) => lead.id === selectedFutureId) || data?.future_follow_up?.[0] || null;
  }, [data, selectedFutureId]);

  async function handleScoreBatch(event) {
    event?.preventDefault();
    setLoading(true);
    setError("");
    setCallPlan(null);
    setData(null);
    setSelectedImmediateId(null);
    setSelectedFutureId(null);
    try {
      const payload = await scoreBatch({ profile, file, assumptions });
      const normalized = normalizeScorePayload(payload);
      setData(normalized);
      setSelectedImmediateId(normalized.call_now?.[0]?.id ?? null);
      setSelectedFutureId(normalized.future_follow_up?.[0]?.id ?? null);
      setActiveTab("call-now");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleGenerateCallPlan() {
    if (!data?.full_worklist?.length) return;
    setError("");
    try {
      const payload = await generateCallPlan(data.full_worklist);
      setCallPlan(payload);
      setActiveTab("call-plan");
    } catch (err) {
      setError(err.message);
    }
  }

  function handleExportCsv() {
    if (!data?.export?.csv) return;
    const blob = new Blob([data.export.csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = data.export.filename || `scored_leads_${profile}.csv`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  return (
    <AppShell
      sidebar={
        <Sidebar
          profile={profile}
          setProfile={setProfile}
          file={file}
          setFile={setFile}
          assumptions={assumptions}
          setAssumptions={setAssumptions}
          onScore={handleScoreBatch}
          loading={loading}
        />
      }
    >
      <Header source={data?.source} loading={loading} />
      {error ? <div className="error-banner">{error}</div> : null}
      <CommandStrip
        summary={data?.summary}
        profileUi={data?.profile_ui}
        onGenerateCallPlan={handleGenerateCallPlan}
        onExportCsv={handleExportCsv}
        disabled={!data || loading}
      />
      <WorkflowTabs activeTab={activeTab} onChange={setActiveTab} />

      <main className="workflow-surface" aria-live="polite">
        {activeTab === "call-now" ? (
          <CallQueue
            title="Route to Sales Queue"
            instruction={data?.profile_ui?.copy?.handoff_definition || "These leads are ready for sales attention."}
            leads={data?.call_now || []}
            selectedLead={selectedImmediate}
            selectedId={selectedImmediateId}
            onSelect={setSelectedImmediateId}
            tone="hot"
            profileUi={data?.profile_ui}
            emptyMessage={loading ? "Loading queue..." : "No leads in this queue."}
          />
        ) : null}

        {activeTab === "future" ? (
          <CallQueue
            title="Needs Review Queue"
            instruction={data?.profile_ui?.copy?.missing_info || "These leads need more details before routing or handoff."}
            leads={data?.future_follow_up || []}
            selectedLead={selectedFuture}
            selectedId={selectedFutureId}
            onSelect={setSelectedFutureId}
            tone="warm"
            profileUi={data?.profile_ui}
            emptyMessage={loading ? "Loading queue..." : "No leads in this queue."}
          />
        ) : null}

        {activeTab === "call-plan" ? (
          <CallPlan
            callPlan={callPlan}
            summary={data?.summary}
            profile={profile}
            profileUi={data?.profile_ui}
            source={data?.source}
            fullWorklist={data?.full_worklist || []}
            onGenerate={handleGenerateCallPlan}
            disabled={!data || loading}
          />
        ) : null}

        {activeTab === "audit" ? <AuditRouting data={data} profileUi={data?.profile_ui} /> : null}
      </main>
    </AppShell>
  );
}
