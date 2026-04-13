import { useEffect, useState } from "react";

import { DiagnosticsPanel } from "../components/config/DiagnosticsPanel";
import { EffectiveConfigForm } from "../components/config/EffectiveConfigForm";
import { apiGet, apiPut } from "../lib/api";

type EffectiveConfig = {
  project?: {
    run_id?: string;
  };
  runtime?: {
    llm?: {
      provider?: string;
      model?: string;
    };
  };
  input?: Record<string, unknown>;
  experiment?: {
    highlight_strategy?: Record<string, unknown>;
  };
  graph?: {
    enabled_agents?: string[];
  };
  validation?: {
    thresholds?: Record<string, unknown>;
  };
  outputs?: Record<string, unknown>;
};

type DiagnosticsPayload = {
  items?: Record<string, unknown>;
};

export function ConfigPage() {
  const [effective, setEffective] = useState<EffectiveConfig | null>(null);
  const [diagnostics, setDiagnostics] = useState<DiagnosticsPayload | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    async function loadConfig() {
      const [effectiveResponse, diagnosticsResponse] = await Promise.all([
        apiGet<{ effective: EffectiveConfig }>("/api/config/effective"),
        apiGet<{ diagnostics: DiagnosticsPayload }>("/api/config/diagnostics")
      ]);

      setEffective(effectiveResponse.effective);
      setDiagnostics(diagnosticsResponse.diagnostics);
    }

    void loadConfig();
  }, []);

  async function handleSave(nextEffective: EffectiveConfig) {
    setIsSaving(true);
    try {
      const response = await apiPut<{ effective: EffectiveConfig }>("/api/config/effective", {
        effective: nextEffective
      });
      setEffective(response.effective);
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <div className="task-workbench-layout" style={{ marginTop: "1.25rem" }}>
      <EffectiveConfigForm effective={effective} isSaving={isSaving} onSave={handleSave} />
      <DiagnosticsPanel diagnostics={diagnostics} />
    </div>
  );
}
