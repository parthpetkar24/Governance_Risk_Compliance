import React from 'react';

export interface RailSection {
  id: string;
  numeral: string;
  label: string;
}

interface LeftIndexRailProps {
  sections: RailSection[];
  activeId: string;
  answeredCount: number;
  totalQuestions: number;
  unjustifiedCount: number;
}

export const LeftIndexRail: React.FC<LeftIndexRailProps> = ({
  sections,
  activeId,
  answeredCount,
  totalQuestions,
  unjustifiedCount,
}) => {
  return (
    <nav className="index-rail" aria-label="Document sections">
      <p className="rail-label">Index</p>
      <ul className="rail-list">
        {sections.map((sec) => (
          <li key={sec.id}>
            <a
              href={`#${sec.id}`}
              className={`rail-link ${activeId === sec.id ? 'active' : ''}`}
              aria-current={activeId === sec.id ? 'location' : undefined}
            >
              <span className="rail-num">{sec.numeral}</span>
              <span>{sec.label}</span>
            </a>
          </li>
        ))}
      </ul>

      <div className="rail-meta">
        <div>
          Interview:{' '}
          <span className="mono">
            {answeredCount}/{totalQuestions}
          </span>
        </div>
        <div style={{ marginTop: 4 }}>
          Exclusion checks:{' '}
          <span className="mono">
            {unjustifiedCount === 0 ? 'Clear' : `${unjustifiedCount} open`}
          </span>
        </div>
      </div>
    </nav>
  );
};
