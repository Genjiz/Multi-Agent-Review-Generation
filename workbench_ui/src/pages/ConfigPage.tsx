import { useEffect, useState } from "react";

import { DiagnosticsPanel } from "../components/config/DiagnosticsPanel";
import { EffectiveConfigForm } from "../components/config/EffectiveConfigForm";
import { TopicLibraryPanel } from "../components/config/TopicLibraryPanel";
import {
  loadExperimentSelection,
  saveExperimentSelection,
  type ExperimentSelection
} from "../lib/experimentSelection";
import { apiGet, apiPost, apiPostForm, apiPut } from "../lib/api";

type EffectiveConfig = {
  project?: {
    run_id?: string;
  };
  runtime?: {
    llm?: {
      model?: string;
      base_url?: string;
      api_key_env?: string;
    };
  };
  input?: {
    topic_id?: string;
    papers_file?: string;
    use_highlights?: boolean;
    highlight_field?: string;
  };
  validation?: {
    thresholds?: {
      min_claim_level_citation_coverage?: number;
      max_unsupported_claim_rate?: number;
    };
  };
};

type DiagnosticItem = {
  title?: string;
  reason?: string;
  value?: unknown;
};

type DiagnosticsPayload = {
  items?: Record<string, DiagnosticItem | unknown>;
};

type TopicSummary = {
  topic_id: string;
  source_file_name?: string | null;
  source_table_file?: string | null;
  papers_file?: string | null;
  paper_count?: number | null;
  skipped_blank_rows?: number | null;
  created_at_utc?: string | null;
  processed_at_utc?: string | null;
  status?: string;
  is_current: boolean;
};

type TopicsResponse = {
  current_topic_id?: string | null;
  topics: TopicSummary[];
};

export function ConfigPage() {
  const [effective, setEffective] = useState<EffectiveConfig | null>(null);
  const [experimentSelection, setExperimentSelection] = useState<ExperimentSelection>(() => loadExperimentSelection());
  const [diagnostics, setDiagnostics] = useState<DiagnosticsPayload | null>(null);
  const [topics, setTopics] = useState<TopicSummary[]>([]);
  const [isSaving, setIsSaving] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [activatingTopicId, setActivatingTopicId] = useState<string | null>(null);

  async function loadPageData() {
    const [effectiveResponse, diagnosticsResponse, topicsResponse] = await Promise.all([
      apiGet<{ effective: EffectiveConfig }>("/api/config/effective"),
      apiGet<{ diagnostics: DiagnosticsPayload }>("/api/config/diagnostics"),
      apiGet<TopicsResponse>("/api/topics")
    ]);

    setEffective(effectiveResponse.effective);
    setDiagnostics(diagnosticsResponse.diagnostics);
    setTopics(topicsResponse.topics);
  }

  useEffect(() => {
    void loadPageData();
  }, []);

  function handleExperimentSelectionChange(nextSelection: ExperimentSelection) {
    setExperimentSelection(saveExperimentSelection(nextSelection));
  }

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

  async function handleUpload(file: File) {
    setIsUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      await apiPostForm("/api/topics/upload", formData);
      await loadPageData();
    } finally {
      setIsUploading(false);
    }
  }

  async function handleActivate(topicId: string) {
    setActivatingTopicId(topicId);
    try {
      await apiPost(`/api/topics/${topicId}/activate`, {});
      await loadPageData();
    } finally {
      setActivatingTopicId(null);
    }
  }

  return (
    <div className="config-page-layout">
      <TopicLibraryPanel
        activatingTopicId={activatingTopicId}
        isUploading={isUploading}
        onActivate={handleActivate}
        onUpload={handleUpload}
        topics={topics}
      />
      <EffectiveConfigForm
        effective={effective}
        experimentSelection={experimentSelection}
        isSaving={isSaving}
        onExperimentSelectionChange={handleExperimentSelectionChange}
        onSave={handleSave}
      />
      <DiagnosticsPanel diagnostics={diagnostics} />
    </div>
  );
}
