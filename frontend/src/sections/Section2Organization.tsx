import React from 'react';
import { SectionHeader } from '../components/SectionHeader';
import type { CertificationTarget, JurisdictionSummary, OrganizationProfile } from '../lib/types';

export const SECTORS = [
  { code: 'MFG', label: 'Manufacturing' },
  { code: 'AGR', label: 'Agriculture & agritech' },
  { code: 'HLT', label: 'Healthcare & life sciences' },
  { code: 'FIN', label: 'Banking, financial services & fintech' },
  { code: 'SAAS', label: 'IT services & software (SaaS)' },
  { code: 'EDU', label: 'Education & training' },
  { code: 'RET', label: 'Retail & e-commerce' },
  { code: 'LOG', label: 'Logistics & transport' },
  { code: 'ENR', label: 'Energy & utilities' },
  { code: 'GOV', label: 'Government & public sector' },
];

const SIZE_BANDS = ['1-10', '11-50', '51-250', '251-1000', 'over 1000'];

const AI_ROLES = [
  'we develop AI systems',
  'we provide AI to others',
  'we deploy third-party AI in our operations',
  'staff use AI tools internally',
  'none',
];

interface Section2Props {
  profile: OrganizationProfile;
  jurisdictions: JurisdictionSummary[];
  onChange: (next: OrganizationProfile) => void;
}

export const Section2Organization: React.FC<Section2Props> = ({
  profile,
  jurisdictions,
  onChange,
}) => {
  const toggleArrayItem = (field: 'sectors' | 'operating_countries' | 'data_subject_countries', value: string) => {
    const cur = profile[field];
    const next = cur.includes(value) ? cur.filter((x) => x !== value) : [...cur, value];
    onChange({ ...profile, [field]: next });
  };

  const toggleAiRole = (role: string) => {
    if (role === 'none') {
      onChange({ ...profile, ai_roles: ['none'] });
      return;
    }
    const withoutNone = profile.ai_roles.filter((r) => r !== 'none');
    const next = withoutNone.includes(role)
      ? withoutNone.filter((r) => r !== role)
      : [...withoutNone, role];
    onChange({ ...profile, ai_roles: next.length ? next : ['none'] });
  };

  return (
    <section id="organization" className="ledger-section" aria-label="Organization">
      <SectionHeader
        numeral="§2"
        title="Organization"
        subtitle="Define operational profile, sectors, jurisdictions, AI roles, and certification scope. Changes autosave and update applicability rules."
      />

      <div className="panel grid-12">
        <div className="col-6 field-group">
          <label className="field-label" htmlFor="org-name">
            Organization legal name
          </label>
          <input
            id="org-name"
            className="input"
            placeholder="e.g. Acme Precision Manufacturing Pvt Ltd"
            value={profile.name}
            onChange={(e) => onChange({ ...profile, name: e.target.value })}
          />
        </div>

        <div className="col-3 field-group">
          <label className="field-label" htmlFor="org-size">
            Size band (including contractors)
          </label>
          <select
            id="org-size"
            className="select"
            value={profile.size_band}
            onChange={(e) => onChange({ ...profile, size_band: e.target.value })}
          >
            {SIZE_BANDS.map((band) => (
              <option key={band} value={band}>
                {band}
              </option>
            ))}
          </select>
        </div>

        <div className="col-3 field-group">
          <span className="field-label">Certification target</span>
          <div className="segmented" role="group" aria-label="Certification target">
            {(
              [
                ['27001', '27001'],
                ['42001', '42001'],
                ['both', 'Both'],
              ] as [CertificationTarget, string][]
            ).map(([val, lbl]) => (
              <button
                key={val}
                type="button"
                className={profile.certification_target === val ? 'active-lime' : ''}
                onClick={() => onChange({ ...profile, certification_target: val })}
              >
                {lbl}
              </button>
            ))}
          </div>
        </div>

        <div className="col-12 field-group">
          <span className="field-label">Sector(s) — multi-select enables matching interview modules</span>
          <div className="chip-grid">
            {SECTORS.map((sec) => {
              const selected = profile.sectors.includes(sec.code);
              return (
                <button
                  key={sec.code}
                  type="button"
                  className={`choice-pill ${selected ? 'selected' : ''}`}
                  onClick={() => toggleArrayItem('sectors', sec.code)}
                  aria-pressed={selected}
                >
                  <span className="mono">{sec.code}</span>
                  <span>{sec.label}</span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="col-6 field-group">
          <span className="field-label">Countries of operation</span>
          <div className="chip-grid">
            {jurisdictions.map((j) => {
              const selected = profile.operating_countries.includes(j.code);
              return (
                <button
                  key={j.code}
                  type="button"
                  className={`choice-pill ${selected ? 'selected' : ''}`}
                  onClick={() => toggleArrayItem('operating_countries', j.code)}
                  aria-pressed={selected}
                >
                  <span className="mono">{j.code}</span>
                  <span>{j.jurisdiction}</span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="col-6 field-group">
          <span className="field-label">Countries of data subjects</span>
          <div className="chip-grid">
            {jurisdictions.map((j) => {
              const selected = profile.data_subject_countries.includes(j.code);
              return (
                <button
                  key={j.code}
                  type="button"
                  className={`choice-pill ${selected ? 'selected' : ''}`}
                  onClick={() => toggleArrayItem('data_subject_countries', j.code)}
                  aria-pressed={selected}
                >
                  <span className="mono">{j.code}</span>
                  <span>{j.jurisdiction}</span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="col-12 field-group">
          <span className="field-label">AI development, provision, deployment or internal use</span>
          <div className="chip-grid">
            {AI_ROLES.map((role) => {
              const selected = profile.ai_roles.includes(role);
              return (
                <button
                  key={role}
                  type="button"
                  className={`choice-pill ${selected ? 'selected' : ''}`}
                  onClick={() => toggleAiRole(role)}
                  aria-pressed={selected}
                >
                  {role}
                </button>
              );
            })}
          </div>
        </div>

        <div className="col-12 field-group">
          <label className="field-label" htmlFor="scope-statement">
            Scope statement
          </label>
          <textarea
            id="scope-statement"
            className="textarea"
            placeholder="Describe business units, locations, systems, products, services in scope, and any deliberate exclusions."
            value={profile.scope_statement}
            onChange={(e) => onChange({ ...profile, scope_statement: e.target.value })}
          />
        </div>
      </div>
    </section>
  );
};
