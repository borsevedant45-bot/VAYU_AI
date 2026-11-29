import React, { useEffect, useState } from 'react';
import { api } from '../../services/api';
import type { NumericalClaim } from '../../types/golden_path';

interface ClaimValueProps {
  claimId: string;
  label: string;
}

export const ClaimValue: React.FC<ClaimValueProps> = ({ claimId, label }) => {
  const [claim, setClaim] = useState<NumericalClaim | null>(null);
  const [unavailable, setUnavailable] = useState<boolean>(false);

  useEffect(() => {
    let active = true;
    setClaim(null);
    setUnavailable(false);
    api.getValidatedClaim(claimId)
      .then((value) => {
        if (active) setClaim(value);
      })
      .catch(() => {
        if (active) setUnavailable(true);
      });
    return () => {
      active = false;
    };
  }, [claimId]);

  if (!claim) {
    return <span role="status">{unavailable ? `${label} unavailable` : `Loading ${label.toLowerCase()}`}</span>;
  }

  const formattedValue = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 }).format(claim.value);
  return <span aria-label={`${label}: ${formattedValue} ${claim.unit}`}>{formattedValue} {claim.unit}</span>;
};
