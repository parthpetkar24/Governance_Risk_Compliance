import React, { useState } from 'react';
import { SectionHeader } from '../components/SectionHeader';
import type { CatalogueControl, StandardKey, StandardStatus } from '../lib/types';

interface Section1Props {
  standards: Record<StandardKey, StandardStatus>;
  onUploadPdf: (standard: StandardKey, file: File) => Promise<void>;
  onSaveManual: (standard: StandardKey, controls: CatalogueControl[]) => Promise<void>;
  onResetSeed: (standard: StandardKey) => Promise<void>;
  onToggleIncludeText: (standard: StandardKey, includeText: boolean) => Promise<void>;
}

export const Section1Standards: React.FC<Section1Props> = ({
  standards,
  onUploadPdf,
  onSaveManual,
  onResetSeed,
  onToggleIncludeText,
}) => {
  const [editingStd, setEditingStd] = useState<StandardKey | null>(null);
  const [draftControls, setDraftControls] = useState<CatalogueControl[]>([]);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const openEditor = (std: StandardKey) => {
    setDraftControls(standards[std].controls.map((c) => ({ ...c })));
    setEditingStd(std);
  };

  const handleFile = async (std: StandardKey, file?: File) => {
    if (!file) return;
    setUploadError(null);
    try {
      await onUploadPdf(std, file);
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : 'PDF upload failed.');
    }
  };

  const handleSaveManual = async () => {
    if (!editingStd) return;
    await onSaveManual(editingStd, draftControls);
    setEditingStd(null);
  };

  const addDraftRow = () => {
    if (!editingStd) return;
    setDraftControls((prev) => [
      ...prev,
      {
        standard: editingStd,
        control_id: editingStd === 'ISO27001' ? 'A.5.1' : 'A.2.2',
        title: '',
        statement: '',
        theme: editingStd === 'ISO27001' ? 'Organizational' : 'A.2 Policies related to AI',
        source: 'manual',
        sort_order: prev.length,
      },
    ]);
  };

  const anyWorkingLabels = standards.ISO27001.is_working_labels || standards.ISO42001.is_working_labels;
  const includeControlText =
    standards.ISO27001.include_control_text || standards.ISO42001.include_control_text;

  return (
    <section id="standards" className="ledger-section" aria-label="Standards">
      <SectionHeader
        numeral="§1"
        title="Standards"
        subtitle="Upload your licensed ISO/IEC 27001:2022 and ISO/IEC 42001:2023 PDFs. Files are parsed locally into SQLite and never committed or sent externally."
      />

      {anyWorkingLabels && (
        <div className="notice-bar" style={{ marginBottom: 16 }}>
          <strong>Working labels active.</strong>{' '}
          Where no licensed PDF has been uploaded, control titles come from neutral working labels in{' '}
          <span className="mono">data/controls_seed.json</span> rather than official standard text.
        </div>
      )}

      {uploadError && (
        <div className="notice-lime-dark" style={{ marginBottom: 16 }}>
          {uploadError}
        </div>
      )}

      <div className="grid-12">
        {(['ISO27001', 'ISO42001'] as StandardKey[]).map((std) => {
          const st = standards[std];
          const label = std === 'ISO27001' ? 'ISO/IEC 27001:2022' : 'ISO/IEC 42001:2023';
          const countMatch = st.parsed_count === st.expected_count && st.warnings.length === 0;
          return (
            <div key={std} className="col-6 panel">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', gap: 12 }}>
                <h3 className="serif" style={{ margin: 0, fontSize: '1.2rem' }}>
                  {label}
                </h3>
                <span className={`status-chip ${countMatch ? 'status-implemented' : 'status-not-implemented'}`}>
                  <span className="mono">
                    {st.parsed_count}/{st.expected_count}
                  </span>{' '}
                  · {st.status}
                </span>
              </div>

              <p className="field-hint" style={{ marginTop: 8, marginBottom: 12 }}>
                Upload your licensed copy of {label} (PDF).
              </p>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center', marginBottom: 12 }}>
                <label className="btn btn-primary btn-sm">
                  Upload PDF
                  <input
                    type="file"
                    accept="application/pdf,.pdf"
                    style={{ display: 'none' }}
                    onChange={(e) => {
                      handleFile(std, e.target.files?.[0]);
                      e.currentTarget.value = '';
                    }}
                  />
                </label>

                <button type="button" className="btn btn-sm" onClick={() => openEditor(std)}>
                  Review / fix rows ({st.controls.length})
                </button>

                {!st.is_working_labels && (
                  <button type="button" className="btn btn-sm" onClick={() => onResetSeed(std)}>
                    Restore working labels
                  </button>
                )}
              </div>

              {st.filename && (
                <div className="field-hint" style={{ marginBottom: 8 }}>
                  Source file: <span className="mono">{st.filename}</span>
                </div>
              )}

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 8 }}>
                {Object.entries(st.theme_counts).map(([theme, cnt]) => (
                  <span key={theme} className="counter-mono">
                    {theme}: {cnt}
                  </span>
                ))}
              </div>

              {st.warnings.length > 0 && (
                <div className="notice-lime-dark" style={{ marginTop: 12 }}>
                  <strong>Count validation warning</strong>
                  <ul style={{ margin: '6px 0 0 18px', padding: 0 }}>
                    {st.warnings.map((w, idx) => (
                      <li key={idx}>{w}</li>
                    ))}
                  </ul>
                  <div style={{ marginTop: 8 }}>
                    <button type="button" className="btn btn-primary btn-sm" onClick={() => openEditor(std)}>
                      Fix parsed rows before continuing
                    </button>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>

      <div className="panel-plain" style={{ marginTop: 16, display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
        <label style={{ display: 'flex', alignItems: 'center', gap: 10, cursor: 'pointer', fontSize: '0.9rem' }}>
          <input
            type="checkbox"
            checked={includeControlText}
            onChange={(e) => {
              onToggleIncludeText('ISO27001', e.target.checked);
              onToggleIncludeText('ISO42001', e.target.checked);
            }}
          />
          <span>
            <strong>Include control text from my licensed copy</strong> in exported Excel and JSON files
            (off by default; exports contain only control IDs, titles, and your entries).
          </span>
        </label>
      </div>

      {editingStd && (
        <div className="panel" style={{ marginTop: 18 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12, flexWrap: 'wrap', gap: 8 }}>
            <h4 className="serif" style={{ margin: 0, fontSize: '1.1rem' }}>
              Manual catalogue review — {editingStd} ({draftControls.length} rows)
            </h4>
            <div style={{ display: 'flex', gap: 8 }}>
              <button type="button" className="btn btn-sm" onClick={addDraftRow}>
                Add row
              </button>
              <button type="button" className="btn btn-primary btn-sm" onClick={handleSaveManual}>
                Save manual catalogue
              </button>
              <button type="button" className="btn btn-sm" onClick={() => setEditingStd(null)}>
                Cancel
              </button>
            </div>
          </div>

          <div className="table-scroll" style={{ maxHeight: 360 }}>
            <table className="ledger-table">
              <thead>
                <tr>
                  <th>Control ID</th>
                  <th>Title</th>
                  <th>Theme / Objective</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {draftControls.map((row, idx) => (
                  <tr key={idx}>
                    <td style={{ width: 120 }}>
                      <input
                        className="inline-input mono"
                        value={row.control_id}
                        onChange={(e) => {
                          const val = e.target.value;
                          setDraftControls((prev) =>
                            prev.map((r, i) => (i === idx ? { ...r, control_id: val } : r)),
                          );
                        }}
                      />
                    </td>
                    <td>
                      <input
                        className="inline-input"
                        value={row.title}
                        onChange={(e) => {
                          const val = e.target.value;
                          setDraftControls((prev) =>
                            prev.map((r, i) => (i === idx ? { ...r, title: val } : r)),
                          );
                        }}
                      />
                    </td>
                    <td style={{ width: 260 }}>
                      <input
                        className="inline-input"
                        value={row.theme}
                        onChange={(e) => {
                          const val = e.target.value;
                          setDraftControls((prev) =>
                            prev.map((r, i) => (i === idx ? { ...r, theme: val } : r)),
                          );
                        }}
                      />
                    </td>
                    <td style={{ width: 90 }}>
                      <button
                        type="button"
                        className="btn btn-sm"
                        onClick={() =>
                          setDraftControls((prev) => prev.filter((_, i) => i !== idx))
                        }
                      >
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
};
