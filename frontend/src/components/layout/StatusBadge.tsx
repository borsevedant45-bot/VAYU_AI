import React from 'react';
import { ProvenanceLabel } from '../../types/api';

interface StatusBadgeProps {
  label: ProvenanceLabel;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ label }) => {
  return (
    <span
      className={`status-pill status-${label}`}
      title={`Data Provenance: ${label}`}
    >
      {label}
    </span>
  );
};
