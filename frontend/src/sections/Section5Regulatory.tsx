import React from 'react';
import { SectionHeader } from '../components/SectionHeader';
import type { JurisdictionOverlay } from '../lib/types';

interface Section5Props {
  overlays: JurisdictionOverlay[];
}

export const Section5Regulatory: React.FC<Section5Props> = ({ overlays }) => {
  return (
    <section id="regulatory" className="ledger-section" aria-label="Regulatory overlay">
      <SectionHeader
        numeral="§5"
        title="Regulatory overlay"
        subtitle="Jurisdiction obligations computed from your selected countries, sectors, and interview responses with date-aware in-force status."
      />

      {overlays.length === 0 ? (
        <div className="notice-bar">
          No jurisdiction packs active. Select countries in §2 Organization or answer P01/P02.
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
          {overlays.map((pack) => (
            <div key={pack.code} className="panel-plain">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', flexWrap: 'wrap', gap: 10 }}>
                <div>
                  <h3 className="serif" style={{ margin: 0, fontSize: '1.3rem' }}>
                    {pack.jurisdiction} — <span className="mono" style={{ fontSize: '1rem' }}>{pack.code}</span>
                  </h3>
                  <div className="field-hint" style={{ marginTop: 4 }}>
                    {pack.instrument} · Version <span className="mono">{pack.version}</span> · Last verified{' '}
                    <span className="mono">{pack.last_verified}</span>
                  </div>
                </div>

                {pack.requires_legal_review ? (
                  <span className="status-chip status-not-implemented">Stub pack — requires legal review</span>
                ) : (
                  <span className="status-chip status-implemented">Verified timeline — review with counsel</span>
                )}
              </div>

              {/* Effective date milestones */}
              <div style={{ marginTop: 14, marginBottom: 14, display: 'flex', flexWrap: 'wrap', gap: 10 }}>
                {pack.effective_dates.map((ed) => (
                  <div
                    key={ed.id}
                    className="panel"
                    style={{ padding: '10px 12px', flex: '1 1 260px' }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                      <span className="mono" style={{ fontWeight: 600, fontSize: '0.82rem' }}>
                        {ed.date}
                      </span>
                      <span
                        className={`status-chip ${
                          ed.status === 'in force' ? 'status-implemented' : 'status-partial'
                        }`}
                      >
                        {ed.status}
                        {ed.status === 'upcoming' ? ` (${ed.days_remaining}d)` : ''}
                      </span>
                    </div>
                    <div style={{ fontSize: '0.84rem', fontWeight: 600, marginTop: 4 }}>{ed.label}</div>
                    {ed.notes && <div className="field-hint" style={{ marginTop: 2 }}>{ed.notes}</div>}
                  </div>
                ))}
              </div>

              {/* Obligations table */}
              <div className="table-scroll" style={{ maxHeight: 420 }}>
                <table className="ledger-table">
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Category</th>
                      <th>Obligation summary</th>
                      <th>Applicable</th>
                      <th>Status &amp; date</th>
                      <th>Citation</th>
                      <th>Mapped ISO controls</th>
                      <th>Gap status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {pack.obligations.map((ob) => {
                      const mapped = [
                        ...ob.mapped_controls.iso27001,
                        ...ob.mapped_controls.iso42001,
                      ];
                      return (
                        <tr key={ob.id}>
                          <td className="mono" style={{ whiteSpace: 'nowrap' }}>{ob.id}</td>
                          <td style={{ textTransform: 'capitalize', minWidth: 130 }}>{ob.category}</td>
                          <td style={{ minWidth: 260 }}>
                            <div>{ob.summary}</div>
                            {ob.penalty_note && (
                              <div className="field-hint" style={{ marginTop: 4 }}>
                                {ob.penalty_note}
                              </div>
                            )}
                          </td>
                          <td style={{ minWidth: 140 }}>
                            <span className="mono" style={{ fontWeight: 600 }}>
                              {ob.applicable ? 'Yes' : 'No'}
                            </span>
                            <div className="field-hint">{ob.applicability_reason}</div>
                          </td>
                          <td style={{ whiteSpace: 'nowrap' }}>
                            <span
                              className={`status-chip ${
                                ob.in_force_status === 'in force' ? 'status-implemented' : 'status-partial'
                              }`}
                            >
                              {ob.in_force_status}
                            </span>
                            <div className="mono field-hint" style={{ marginTop: 4 }}>
                              {ob.effective_date}
                              {ob.in_force_status === 'upcoming' ? ` · ${ob.days_remaining} days` : ''}
                            </div>
                          </td>
                          <td style={{ minWidth: 160 }}>
                            {ob.citation ? (
                              <span className="mono" style={{ fontSize: '12px' }}>{ob.citation}</span>
                            ) : (
                              <span className="field-hint">Pending legal verification</span>
                            )}
                          </td>
                          <td className="mono" style={{ minWidth: 130, fontSize: '12px' }}>
                            {mapped.length ? mapped.join(', ') : '—'}
                          </td>
                          <td>
                            <span
                              className={`status-chip ${
                                ob.gap_status === 'Addressed'
                                  ? 'status-implemented'
                                  : ob.gap_status === 'Partial gap'
                                    ? 'status-partial'
                                    : ob.gap_status === 'Not applicable'
                                      ? 'status-not-applicable'
                                      : 'status-not-implemented'
                              }`}
                            >
                              {ob.gap_status}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
};
