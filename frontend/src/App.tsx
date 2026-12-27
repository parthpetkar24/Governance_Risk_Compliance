import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { HeaderBand } from './components/HeaderBand';
import { LeftIndexRail, type RailSection } from './components/LeftIndexRail';
import { api } from './lib/api';
import type {
  CatalogueControl,
  JurisdictionOverlay,
  JurisdictionSummary,
  OrganizationProfile,
  Question,
  QuestionResponse,
  SoARow,
  StandardKey,
  StandardStatus,
} from './lib/types';
import { Section1Standards } from './sections/Section1Standards';
import { Section2Organization } from './sections/Section2Organization';
import { Section3Interview } from './sections/Section3Interview';
import { Section4SoA } from './sections/Section4SoA';
import { Section5Regulatory } from './sections/Section5Regulatory';
import { Section6Export } from './sections/Section6Export';

const RAIL_SECTIONS: RailSection[] = [
  { id: 'standards', numeral: '§1', label: 'Standards' },
  { id: 'organization', numeral: '§2', label: 'Organization' },
  { id: 'interview', numeral: '§3', label: 'Interview' },
  { id: 'soa', numeral: '§4', label: 'Statement of Applicability' },
  { id: 'regulatory', numeral: '§5', label: 'Regulatory overlay' },
  { id: 'export', numeral: '§6', label: 'Export' },
];

export const App: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeSection, setActiveSection] = useState<string>('standards');

  const [standards, setStandards] = useState<Record<StandardKey, StandardStatus> | null>(null);
  const [profile, setProfile] = useState<OrganizationProfile | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [responses, setResponses] = useState<Record<string, QuestionResponse>>({});
  const [soaRows, setSoaRows] = useState<SoARow[]>([]);
  const [unjustifiedExclusions, setUnjustifiedExclusions] = useState<string[]>([]);
  const [jurisdictions, setJurisdictions] = useState<JurisdictionSummary[]>([]);
  const [overlays, setOverlays] = useState<JurisdictionOverlay[]>([]);

  const profileTimer = useRef<number | null>(null);
  const responseTimers = useRef<Record<string, number>>({});

  const refreshDerived = useCallback(async () => {
    const [soaData, regData] = await Promise.all([api.getSoa(), api.getRegulatory()]);
    setSoaRows(soaData.rows);
    setUnjustifiedExclusions(soaData.unjustified_exclusions);
    setOverlays(regData);
  }, []);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [stds, prof, qData, jurList, soaData, regData] = await Promise.all([
        api.getStandards(),
        api.getProfile(),
        api.getQuestions(),
        api.listJurisdictions(),
        api.getSoa(),
        api.getRegulatory(),
      ]);
      setStandards(stds);
      setProfile(prof);
      setQuestions(qData.questions);
      setResponses(qData.responses);
      setJurisdictions(jurList);
      setSoaRows(soaData.rows);
      setUnjustifiedExclusions(soaData.unjustified_exclusions);
      setOverlays(regData);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load workspace state.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  // Track scroll position for left index rail
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            setActiveSection(entry.target.id);
          }
        }
      },
      { rootMargin: '-20% 0px -65% 0px', threshold: 0.01 },
    );
    for (const sec of RAIL_SECTIONS) {
      const el = document.getElementById(sec.id);
      if (el) observer.observe(el);
    }
    return () => observer.disconnect();
  }, [loading]);

  const handleUploadPdf = async (std: StandardKey, file: File) => {
    setSyncing(true);
    try {
      const updated = await api.uploadStandardPdf(std, file);
      setStandards((prev) => (prev ? { ...prev, [std]: updated } : prev));
      await refreshDerived();
    } finally {
      setSyncing(false);
    }
  };

  const handleSaveManual = async (std: StandardKey, controls: CatalogueControl[]) => {
    setSyncing(true);
    try {
      const updated = await api.updateStandardManual(std, controls);
      setStandards((prev) => (prev ? { ...prev, [std]: updated } : prev));
      await refreshDerived();
    } finally {
      setSyncing(false);
    }
  };

  const handleResetSeed = async (std: StandardKey) => {
    setSyncing(true);
    try {
      const updated = await api.resetStandardSeed(std);
      setStandards((prev) => (prev ? { ...prev, [std]: updated } : prev));
      await refreshDerived();
    } finally {
      setSyncing(false);
    }
  };

  const handleToggleIncludeText = async (std: StandardKey, includeText: boolean) => {
    const updated = await api.toggleIncludeControlText(std, includeText);
    setStandards((prev) => (prev ? { ...prev, [std]: updated } : prev));
  };

  const handleProfileChange = (next: OrganizationProfile) => {
    setProfile(next);
    if (profileTimer.current) {
      window.clearTimeout(profileTimer.current);
    }
    profileTimer.current = window.setTimeout(async () => {
      setSyncing(true);
      try {
        await api.saveProfile(next);
        await refreshDerived();
      } finally {
        setSyncing(false);
      }
    }, 300);
  };

  const handleSaveResponse = (
    questionId: string,
    payload: Omit<QuestionResponse, 'question_id' | 'updated_at'>,
  ) => {
    setResponses((prev) => ({
      ...prev,
      [questionId]: { question_id: questionId, ...payload },
    }));
    if (responseTimers.current[questionId]) {
      window.clearTimeout(responseTimers.current[questionId]);
    }
    responseTimers.current[questionId] = window.setTimeout(async () => {
      setSyncing(true);
      try {
        await api.saveResponse(questionId, payload);
        await refreshDerived();
      } finally {
        setSyncing(false);
      }
    }, 250);
  };

  const handlePatchSoaRow = async (
    standard: StandardKey,
    controlId: string,
    patch: Partial<Pick<SoARow, 'applicable' | 'justification' | 'implementation_status' | 'control_owner'>>,
  ) => {
    setSyncing(true);
    try {
      await api.patchSoaRow(standard, controlId, patch);
      await refreshDerived();
    } finally {
      setSyncing(false);
    }
  };

  const handleResetSoaRow = async (standard: StandardKey, controlId: string) => {
    setSyncing(true);
    try {
      await api.resetSoaRow(standard, controlId);
      await refreshDerived();
    } finally {
      setSyncing(false);
    }
  };

  const handleRegenerateSoa = async () => {
    setSyncing(true);
    try {
      const res = await api.regenerateSoa();
      setSoaRows(res.rows);
      setUnjustifiedExclusions(res.unjustified_exclusions);
      const regData = await api.getRegulatory();
      setOverlays(regData);
    } finally {
      setSyncing(false);
    }
  };

  const clearPendingTimers = () => {
    if (profileTimer.current) {
      window.clearTimeout(profileTimer.current);
      profileTimer.current = null;
    }
    for (const key of Object.keys(responseTimers.current)) {
      window.clearTimeout(responseTimers.current[key]);
      delete responseTimers.current[key];
    }
  };

  const handleImportJson = async (file: File) => {
    clearPendingTimers();
    setSyncing(true);
    try {
      await api.importJson(file);
      await loadAll();
    } finally {
      setSyncing(false);
    }
  };

  const handleResetWorkspace = async () => {
    clearPendingTimers();
    setSyncing(true);
    try {
      await api.resetWorkspace();
      await loadAll();
    } finally {
      setSyncing(false);
    }
  };

  const handleLoadSample = async () => {
    clearPendingTimers();
    setSyncing(true);
    try {
      await api.loadSampleData();
      await loadAll();
    } finally {
      setSyncing(false);
    }
  };

  const answeredCount = useMemo(
    () => Object.values(responses).filter((r) => r.status !== 'unanswered').length,
    [responses],
  );

  return (
    <div>
      {(loading || syncing) && (
        <div className="loading-bar" role="progressbar" aria-label="Syncing">
          <div className="loading-bar-inner" />
        </div>
      )}

      <HeaderBand
        onResetWorkspace={handleResetWorkspace}
        onLoadSample={handleLoadSample}
        busy={loading || syncing}
      />

      {error && (
        <div style={{ maxWidth: 1320, margin: '20px auto 0', padding: '0 32px' }}>
          <div className="notice-lime-dark">
            <strong>Connection error.</strong> {error}{' '}
            <button type="button" className="btn btn-primary btn-sm" onClick={loadAll} style={{ marginLeft: 10 }}>
              Retry
            </button>
          </div>
        </div>
      )}

      <div className="app-shell">
        <LeftIndexRail
          sections={RAIL_SECTIONS}
          activeId={activeSection}
          answeredCount={answeredCount}
          totalQuestions={questions.length}
          unjustifiedCount={unjustifiedExclusions.length}
        />

        <main className="main-ledger">
          {loading || !standards || !profile ? (
            <div className="panel">Loading Annex ledger and control catalogues...</div>
          ) : (
            <>
              <Section1Standards
                standards={standards}
                onUploadPdf={handleUploadPdf}
                onSaveManual={handleSaveManual}
                onResetSeed={handleResetSeed}
                onToggleIncludeText={handleToggleIncludeText}
              />

              <Section2Organization
                profile={profile}
                jurisdictions={jurisdictions}
                onChange={handleProfileChange}
              />

              <Section3Interview
                profile={profile}
                questions={questions}
                responses={responses}
                onSaveResponse={handleSaveResponse}
              />

              <Section4SoA
                rows={soaRows}
                unjustifiedExclusions={unjustifiedExclusions}
                onPatchRow={handlePatchSoaRow}
                onResetRow={handleResetSoaRow}
                onRegenerate={handleRegenerateSoa}
              />

              <Section5Regulatory overlays={overlays} />

              <Section6Export
                rows={soaRows}
                unjustifiedExclusions={unjustifiedExclusions}
                onDownloadExcel={api.downloadExcel}
                onDownloadJson={api.downloadJson}
                onImportJson={handleImportJson}
                onLoadSample={handleLoadSample}
                onResetWorkspace={handleResetWorkspace}
              />
            </>
          )}
        </main>
      </div>
    </div>
  );
};

export default App;
