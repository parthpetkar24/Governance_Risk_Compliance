import React from 'react';
import type { ImplementationStatus } from '../lib/types';

export const StatusChip: React.FC<{ status: ImplementationStatus }> = ({ status }) => {
  const cls =
    status === 'Implemented'
      ? 'status-implemented'
      : status === 'Partially implemented'
        ? 'status-partial'
        : status === 'Planned'
          ? 'status-planned'
          : status === 'Not applicable'
            ? 'status-not-applicable'
            : 'status-not-implemented';

  return <span className={`status-chip ${cls}`}>{status}</span>;
};
