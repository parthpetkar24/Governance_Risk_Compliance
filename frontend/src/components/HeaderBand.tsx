import React, { useState } from 'react';

interface HeaderBandProps {
  onResetWorkspace: () => Promise<void>;
  onLoadSample: () => Promise<void>;
  busy?: boolean;
}

export const HeaderBand: React.FC<HeaderBandProps> = ({
  onResetWorkspace,
  onLoadSample,
  busy = false,
}) => {
  const [confirmingReset, setConfirmingReset] = useState(false);

  const handleConfirmReset = async () => {
    setConfirmingReset(false);
    await onResetWorkspace();
  };

  return (
    <header className="site-header midnight-surface">
      <div className="site-header-inner">
        <div className="brand-lockup">
          <h1 className="brand-title">Annex</h1>
          <p className="brand-descriptor">
            Statement of Applicability &amp; Regulatory Registry — ISO/IEC 27001:2022 · ISO/IEC 42001:2023
          </p>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10 }}>
          <span className="draft-badge">Draft for human review — not audit or legal advice</span>

          <button
            type="button"
            className="btn btn-sm"
            disabled={busy}
            onClick={onLoadSample}
            style={{
              backgroundColor: 'var(--color-midnight)',
              color: 'var(--color-ivory)',
              borderColor: 'var(--color-ivory)',
            }}
          >
            Load sample data
          </button>

          {!confirmingReset ? (
            <button
              type="button"
              className="btn btn-sm"
              disabled={busy}
              onClick={() => setConfirmingReset(true)}
              style={{
                backgroundColor: 'var(--color-ivory)',
                color: 'var(--color-midnight)',
                borderColor: 'var(--color-ivory)',
              }}
            >
              Reset workspace
            </button>
          ) : (
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
              <button
                type="button"
                className="btn btn-primary btn-sm"
                disabled={busy}
                onClick={handleConfirmReset}
              >
                Confirm reset
              </button>
              <button
                type="button"
                className="btn btn-sm"
                disabled={busy}
                onClick={() => setConfirmingReset(false)}
                style={{
                  backgroundColor: 'var(--color-midnight)',
                  color: 'var(--color-ivory)',
                  borderColor: 'var(--color-ivory)',
                }}
              >
                Cancel
              </button>
            </span>
          )}
        </div>
      </div>
    </header>
  );
};
