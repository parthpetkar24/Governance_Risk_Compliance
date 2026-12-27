import React, { useState } from 'react';
import { SectionHeader } from '../components/SectionHeader';
import type { SoARow } from '../lib/types';

interface Section6Props {
  rows: SoARow[];
  unjustifiedExclusions: string[];
  onDownloadExcel: () => Promise<void>;
  onDownloadJson: () => Promise<void>;
  onImportJson: (file: File) => Promise<void>;
  onLoadSample: () => Promise<void>;
  onResetWorkspace: () => Promise<void>;
}

export const Section6Export: React.FC<Section6Props> = ({
  rows,
  unjustifiedExclusions,
  onDownloadExcel,
  onDownloadJson,
  onImportJson,
  onLoadSample,
  onResetWorkspace,
}) => {
  const [exportError, setExportError] = useState<string | null>(null);
  const [importNotice, setImportNotice] = useState<string | null>(null);
  const [confirmReset, setConfirmReset] = useState(false);

  const countBy = (fn: (r: SoARow) => boolean) => rows.filter(fn).length;

  const summary = [
    { label: 'Total controls', val: rows.length },
    { label: 'Applicable (Yes)', val: countBy((r) => r.applicable) },
    { label: 'Excluded (No)', val: countBy((r) => !r.applicable) },
    { label: 'Implemented', val: countBy((r) => r.implementation_status === 'Implemented') },
    { label: 'Partially implemented', val: countBy((r) => r.implementation_status === 'Partially implemented') },
    { label: 'Planned', val: countBy((r) => r.implementation_status === 'Planned') },
    { label: 'Not implemented', val: countBy((r) => r.implementation_status === 'Not implemented') },
    { label: 'Flagged for review', val: countBy((r) => r.review_flag) },
  ];

  const handleExcel = async () => {
    setExportError(null);
    try {
      await onDownloadExcel();
    } catch (err) {
      setExportError(err instanceof Error ? err.message : 'Excel export failed.');
    }
  };

  const handleImport = async (file?: File) => {
    if (!file) return;
    setExportError(null);
    setImportNotice(null);
    try {
      await onImportJson(file);
      setImportNotice(`Imported state from ${file.name}.`);
    } catch (err) {
      setExportError(err instanceof Error ? err.message : 'JSON import failed.');
    }
  };

  return (
    <section id="export" className="ledger-section" aria-label="Export">
      <SectionHeader
        numeral="§6"
        title="Export"
        subtitle="Generate the 7-sheet Excel Statement of Applicability workbook or back up and restore full workspace state as JSON."
      />

      <div className="notice-bar" style={{ marginBottom: 16 }}>
        <strong>Draft notice.</strong> All generated outputs are drafts prepared for human review and must not be
        treated as certification, an audit result, or legal advice.
      </div>

      <div className="grid-12" style={{ marginBottom: 18 }}>
        {summary.map((item) => (
          <div key={item.label} className="col-3 panel">
            <div className="field-hint">{item.label}</div>
            <div className="mono" style={{ fontSize: '1.6rem', fontWeight: 600, marginTop: 4 }}>
              {item.val}
            </div>
          </div>
        ))}
      </div>

      {unjustifiedExclusions.length > 0 && (
        <div className="notice-lime-dark" style={{ marginBottom: 16 }}>
          <strong>Excel export blocked.</strong> Provide a justification in §4 for all excluded controls before
          downloading: <span className="mono">{unjustifiedExclusions.join(', ')}</span>
        </div>
      )}

      {exportError && (
        <div className="notice-lime-dark" style={{ marginBottom: 16 }}>
          {exportError}
        </div>
      )}

      {importNotice && (
        <div className="notice-bar" style={{ marginBottom: 16 }}>
          {importNotice}
        </div>
      )}

      <div className="panel-plain" style={{ display: 'flex', flexWrap: 'wrap', gap: 12, alignItems: 'center' }}>
        <button
          type="button"
          className="btn btn-primary"
          disabled={unjustifiedExclusions.length > 0}
          onClick={handleExcel}
        >
          Download Excel (.xlsx)
        </button>

        <button type="button" className="btn" onClick={onDownloadJson}>
          Download JSON (full state)
        </button>

        <label className="btn">
          Import JSON
          <input
            type="file"
            accept="application/json,.json"
            style={{ display: 'none' }}
            onChange={(e) => {
              handleImport(e.target.files?.[0]);
              e.currentTarget.value = '';
            }}
          />
        </label>

        <button
          type="button"
          className="btn"
          onClick={async () => {
            setExportError(null);
            await onLoadSample();
            setImportNotice('Loaded sample manufacturing and AI governance dataset.');
          }}
        >
          Load sample data
        </button>

        {!confirmReset ? (
          <button type="button" className="btn btn-dark" onClick={() => setConfirmReset(true)}>
            Reset workspace
          </button>
        ) : (
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
            <button
              type="button"
              className="btn btn-primary"
              onClick={async () => {
                setConfirmReset(false);
                setExportError(null);
                await onResetWorkspace();
                setImportNotice('Workspace reset to clean initial state.');
              }}
            >
              Confirm reset
            </button>
            <button type="button" className="btn" onClick={() => setConfirmReset(false)}>
              Cancel
            </button>
          </span>
        )}
      </div>
    </section>
  );
};
