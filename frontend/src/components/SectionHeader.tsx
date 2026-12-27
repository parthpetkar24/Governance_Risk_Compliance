import React from 'react';

interface SectionHeaderProps {
  numeral: string;
  title: string;
  subtitle: string;
}

export const SectionHeader: React.FC<SectionHeaderProps> = ({ numeral, title, subtitle }) => {
  return (
    <div className="section-header">
      <div className="section-numeral">{numeral}</div>
      <div>
        <h2 className="section-title">{title}</h2>
        <p className="section-subtitle">{subtitle}</p>
      </div>
    </div>
  );
};
