import React, { useMemo, useState } from 'react';
import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  useReactTable,
} from '@tanstack/react-table';
import { SectionHeader } from '../components/SectionHeader';
import { StatusChip } from '../components/StatusChip';
import type { ImplementationStatus, SoARow, StandardKey } from '../lib/types';

type StandardFilter = 'ISO27001' | 'ISO42001' | 'All';

interface Section4Props {
  rows: SoARow[];
  unjustifiedExclusions: string[];
  onPatchRow: (
    standard: StandardKey,
    controlId: string,
    patch: Partial<Pick<SoARow, 'applicable' | 'justification' | 'implementation_status' | 'control_owner'>>,
  ) => Promise<void>;
  onResetRow: (standard: StandardKey, controlId: string) => Promise<void>;
  onRegenerate: () => Promise<void>;
}

const columnHelper = createColumnHelper<SoARow>();

const STATUS_OPTIONS: ImplementationStatus[] = [
  'Implemented',
  'Partially implemented',
  'Planned',
  'Not implemented',
  'Not applicable',
];

export const Section4SoA: React.FC<Section4Props> = ({
  rows,
  unjustifiedExclusions,
  onPatchRow,
  onResetRow,
  onRegenerate,
}) => {
  const [standardFilter, setStandardFilter] = useState<StandardFilter>('All');
  const [searchText, setSearchText] = useState('');
  const [applicableFilter, setApplicableFilter] = useState<'all' | 'yes' | 'no'>('all');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [reviewFilter, setReviewFilter] = useState<'all' | 'flagged'>('all');
  const [groupByTheme, setGroupByTheme] = useState(false);

  const [draftEdits, setDraftEdits] = useState<Record<string, { justification?: string; control_owner?: string }>>({});

  const filteredRows = useMemo(() => {
    const q = searchText.trim().toLowerCase();
    return rows.filter((r) => {
      if (standardFilter !== 'All' && r.standard !== standardFilter) return false;
      if (applicableFilter === 'yes' && !r.applicable) return false;
      if (applicableFilter === 'no' && r.applicable) return false;
      if (statusFilter !== 'all' && r.implementation_status !== statusFilter) return false;
      if (reviewFilter === 'flagged' && !r.review_flag) return false;
      if (q) {
        const hay = `${r.control_id} ${r.control_title} ${r.theme} ${r.justification} ${r.control_owner}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [rows, standardFilter, applicableFilter, statusFilter, reviewFilter, searchText]);

  const columns = useMemo(
    () => [
      columnHelper.accessor('standard', {
        header: 'Standard',
        cell: (info) => (
          <span className="mono" style={{ whiteSpace: 'nowrap' }}>
            {info.getValue() === 'ISO27001' ? '27001' : '42001'}
          </span>
        ),
      }),
      columnHelper.accessor('control_id', {
        header: 'Control ID',
        cell: (info) => {
          const row = info.row.original;
          return (
            <div style={{ whiteSpace: 'nowrap' }}>
              <span className="mono" style={{ fontWeight: 600 }}>
                {info.getValue()}
              </span>
              {row.is_edited && <span className="edited-badge">Edited</span>}
            </div>
          );
        },
      }),
      columnHelper.accessor('control_title', {
        header: 'Control title',
        cell: (info) => <div style={{ minWidth: 180 }}>{info.getValue()}</div>,
      }),
      columnHelper.accessor('theme', {
        header: 'Theme or objective',
        cell: (info) => <div style={{ minWidth: 150 }}>{info.getValue()}</div>,
      }),
      columnHelper.accessor('applicable', {
        header: 'Applicable',
        cell: (info) => {
          const row = info.row.original;
          return (
            <select
              aria-label={`Applicable for ${row.standard} ${row.control_id}`}
              className="inline-select"
              style={{ minWidth: 72 }}
              value={row.applicable ? 'Yes' : 'No'}
              onChange={(e) =>
                onPatchRow(row.standard, row.control_id, {
                  applicable: e.target.value === 'Yes',
                })
              }
            >
              <option value="Yes">Yes</option>
              <option value="No">No</option>
            </select>
          );
        },
      }),
      columnHelper.accessor('justification', {
        header: 'Justification (inclusion or exclusion)',
        cell: (info) => {
          const row = info.row.original;
          const pk = `${row.standard}:${row.control_id}`;
          const draft = draftEdits[pk]?.justification;
          const value = draft !== undefined ? draft : row.justification;
          const missingExclusionJust = !row.applicable && !value.trim();

          return (
            <div>
              <textarea
                aria-label={`Justification for ${row.standard} ${row.control_id}`}
                className="inline-textarea"
                style={
                  missingExclusionJust
                    ? { border: '2px solid var(--color-midnight)', backgroundColor: 'var(--color-deeper-ivory)' }
                    : undefined
                }
                placeholder={row.applicable ? 'Inclusion justification...' : 'Required exclusion justification...'}
                value={value}
                onChange={(e) => {
                  const nextVal = e.target.value;
                  setDraftEdits((prev) => ({
                    ...prev,
                    [pk]: { ...prev[pk], justification: nextVal },
                  }));
                }}
                onBlur={() => {
                  if (draft !== undefined && draft !== row.justification) {
                    onPatchRow(row.standard, row.control_id, { justification: draft });
                  }
                }}
              />
              {row.is_edited && (
                <button
                  type="button"
                  className="btn btn-sm"
                  style={{ marginTop: 4 }}
                  onClick={() => {
                    setDraftEdits((prev) => {
                      const copy = { ...prev };
                      delete copy[pk];
                      return copy;
                    });
                    onResetRow(row.standard, row.control_id);
                  }}
                >
                  Reset row
                </button>
              )}
            </div>
          );
        },
      }),
      columnHelper.accessor('implementation_status', {
        header: 'Implementation status',
        cell: (info) => {
          const row = info.row.original;
          return (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 5, minWidth: 165 }}>
              <StatusChip status={row.implementation_status} />
              <select
                aria-label={`Implementation status for ${row.standard} ${row.control_id}`}
                className="inline-select"
                value={row.implementation_status}
                onChange={(e) =>
                  onPatchRow(row.standard, row.control_id, {
                    implementation_status: e.target.value as ImplementationStatus,
                  })
                }
              >
                {STATUS_OPTIONS.map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>
            </div>
          );
        },
      }),
      columnHelper.accessor('basis', {
        header: 'Basis',
        cell: (info) => {
          const items = info.getValue();
          if (!items.length) return <span className="field-hint">None</span>;
          return (
            <div style={{ minWidth: 160, fontSize: '12px' }}>
              {items.map((b) => (
                <div key={b.question_id}>
                  <span className="mono" style={{ fontWeight: 600 }}>
                    {b.question_id}
                  </span>
                  :{' '}
                  {b.status === 'unanswered'
                    ? '—'
                    : b.status === 'not_sure'
                      ? 'Not sure'
                      : b.status === 'not_applicable'
                        ? 'N/A'
                        : Array.isArray(b.answer)
                          ? b.answer.join(', ')
                          : String(b.answer).slice(0, 32)}
                </div>
              ))}
            </div>
          );
        },
      }),
      columnHelper.accessor('risk_driver', {
        header: 'Risk driver',
        cell: (info) => <div style={{ minWidth: 150 }}>{info.getValue()}</div>,
      }),
      columnHelper.accessor('control_owner', {
        header: 'Control owner',
        cell: (info) => {
          const row = info.row.original;
          const pk = `${row.standard}:${row.control_id}`;
          const draft = draftEdits[pk]?.control_owner;
          const value = draft !== undefined ? draft : row.control_owner;
          return (
            <input
              aria-label={`Control owner for ${row.standard} ${row.control_id}`}
              className="inline-input"
              style={{ minWidth: 140 }}
              value={value}
              onChange={(e) => {
                const nextVal = e.target.value;
                setDraftEdits((prev) => ({
                  ...prev,
                  [pk]: { ...prev[pk], control_owner: nextVal },
                }));
              }}
              onBlur={() => {
                if (draft !== undefined && draft !== row.control_owner) {
                  onPatchRow(row.standard, row.control_id, { control_owner: draft });
                }
              }}
            />
          );
        },
      }),
      columnHelper.accessor('evidence_expected', {
        header: 'Evidence expected',
        cell: (info) => <div style={{ minWidth: 180, fontSize: '12px' }}>{info.getValue()}</div>,
      }),
      columnHelper.accessor('regulatory_refs', {
        header: 'Regulatory refs',
        cell: (info) => (
          <div className="mono" style={{ minWidth: 100, fontSize: '11.5px' }}>
            {info.getValue().length ? info.getValue().join(', ') : '—'}
          </div>
        ),
      }),
      columnHelper.accessor('confidence', {
        header: 'Confidence',
        cell: (info) => <span className="mono">{info.getValue()}</span>,
      }),
      columnHelper.accessor('review_flag', {
        header: 'Review flag',
        cell: (info) =>
          info.getValue() ? (
            <span className="status-chip status-not-implemented">Review</span>
          ) : (
            <span className="field-hint">Clear</span>
          ),
      }),
    ],
    [draftEdits, onPatchRow, onResetRow],
  );

  const table = useReactTable({
    data: filteredRows,
    columns,
    getCoreRowModel: getCoreRowModel(),
  });

  const handleRowKeyDown = (e: React.KeyboardEvent<HTMLTableRowElement>, rowIdx: number) => {
    if (e.target instanceof HTMLTextAreaElement || e.target instanceof HTMLSelectElement) {
      return;
    }
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      const next = document.querySelector<HTMLTableRowElement>(`tr[data-soa-row="${rowIdx + 1}"]`);
      next?.focus();
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      const prev = document.querySelector<HTMLTableRowElement>(`tr[data-soa-row="${rowIdx - 1}"]`);
      prev?.focus();
    }
  };

  let lastTheme = '';

  return (
    <section id="soa" className="ledger-section" aria-label="Statement of Applicability">
      <SectionHeader
        numeral="§4"
        title="Statement of Applicability"
        subtitle="Derived deterministically from your profile and interview responses. Inline edits are marked Edited and preserved across regenerations."
      />

      {unjustifiedExclusions.length > 0 && (
        <div className="notice-lime-dark" style={{ marginBottom: 16 }} role="alert">
          <strong>Unjustified exclusions checklist ({unjustifiedExclusions.length}) — Export blocked until resolved:</strong>
          <ul style={{ margin: '6px 0 0 18px', padding: 0 }}>
            {unjustifiedExclusions.map((item) => (
              <li key={item} className="mono">
                {item} — provide an exclusion justification in column 6.
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="panel" style={{ marginBottom: 14, display: 'flex', flexWrap: 'wrap', gap: 12, alignItems: 'center', justifyContent: 'space-between' }}>
        <div className="segmented" role="group" aria-label="Standard switcher">
          {(['ISO27001', 'ISO42001', 'All'] as StandardFilter[]).map((opt) => (
            <button
              key={opt}
              type="button"
              className={standardFilter === opt ? 'active' : ''}
              onClick={() => setStandardFilter(opt)}
            >
              {opt === 'ISO27001' ? 'ISO 27001' : opt === 'ISO42001' ? 'ISO 42001' : 'All'}
            </button>
          ))}
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center', flex: 1, justifyContent: 'flex-end' }}>
          <input
            aria-label="Search Statement of Applicability"
            className="input"
            style={{ width: 210 }}
            placeholder="Search ID, title, owner..."
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
          />

          <select
            aria-label="Filter by applicability"
            className="select"
            style={{ width: 130 }}
            value={applicableFilter}
            onChange={(e) => setApplicableFilter(e.target.value as 'all' | 'yes' | 'no')}
          >
            <option value="all">Applicable: All</option>
            <option value="yes">Applicable: Yes</option>
            <option value="no">Applicable: No</option>
          </select>

          <select
            aria-label="Filter by implementation status"
            className="select"
            style={{ width: 185 }}
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="all">Status: All</option>
            {STATUS_OPTIONS.map((st) => (
              <option key={st} value={st}>
                {st}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by review flag"
            className="select"
            style={{ width: 140 }}
            value={reviewFilter}
            onChange={(e) => setReviewFilter(e.target.value as 'all' | 'flagged')}
          >
            <option value="all">Review: All</option>
            <option value="flagged">Flagged only</option>
          </select>

          <label style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: '0.85rem', cursor: 'pointer' }}>
            <input
              type="checkbox"
              checked={groupByTheme}
              onChange={(e) => setGroupByTheme(e.target.checked)}
            />
            Group by theme
          </label>

          <button type="button" className="btn btn-sm" onClick={onRegenerate}>
            Regenerate
          </button>
        </div>
      </div>

      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8, fontSize: '0.84rem' }}>
        <span className="mono">
          Showing {filteredRows.length} of {rows.length} controls
        </span>
        <span className="field-hint">Use Up/Down arrows on focused rows, Tab across inline editors.</span>
      </div>

      <div className="table-scroll">
        <table className="ledger-table">
          <thead>
            {table.getHeaderGroups().map((hg) => (
              <tr key={hg.id}>
                {hg.headers.map((header) => (
                  <th key={header.id}>
                    {flexRender(header.column.columnDef.header, header.getContext())}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.length === 0 ? (
              <tr>
                <td colSpan={14} style={{ padding: 20, textAlign: 'center' }}>
                  No controls match the active filters.
                </td>
              </tr>
            ) : (
              table.getRowModel().rows.map((row, idx) => {
                const themeName = `${row.original.standard === 'ISO27001' ? 'ISO 27001' : 'ISO 42001'} — ${row.original.theme}`;
                const showGroupHeader = groupByTheme && themeName !== lastTheme;
                lastTheme = themeName;
                return (
                  <React.Fragment key={row.id}>
                    {showGroupHeader && (
                      <tr className="theme-group-row">
                        <td colSpan={14}>{themeName}</td>
                      </tr>
                    )}
                    <tr
                      tabIndex={0}
                      data-soa-row={idx}
                      onKeyDown={(e) => handleRowKeyDown(e, idx)}
                    >
                      {row.getVisibleCells().map((cell) => (
                        <td key={cell.id}>
                          {flexRender(cell.column.columnDef.cell, cell.getContext())}
                        </td>
                      ))}
                    </tr>
                  </React.Fragment>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
};
