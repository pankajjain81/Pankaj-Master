import React from 'react';
import { TrendingUp, Building2, Users } from 'lucide-react';
import { Card } from '@/components/ui/card';

const SummaryCards = ({ data }) => {
  const topGapUp = data.candidates[0]?.estimated_gap_up || 'N/A';
  const avgSignals = data.candidates.length > 0
    ? Math.round(
        data.candidates.reduce((acc, c) => {
          const signals = Object.values(c.signals).filter(Boolean).length;
          return acc + signals;
        }, 0) / data.candidates.length
      )
    : 0;

  const sectorDistribution = data.candidates.reduce((acc, c) => {
    acc[c.sector] = (acc[c.sector] || 0) + 1;
    return acc;
  }, {});
  const topSector = Object.entries(sectorDistribution).sort((a, b) => b[1] - a[1])[0]?.[0] || 'N/A';

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
      <Card className="bg-[#121212] border border-[#262626] p-4 hover:border-[#404040] duration-75" data-testid="summary-card-top-gap">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-[10px] uppercase tracking-widest text-[#737373] mb-2">Top Gap-Up Estimate</p>
            <p className="mono text-2xl font-bold text-[#22C55E]">{topGapUp}</p>
            <p className="text-xs text-[#A3A3A3] mt-1">{data.candidates[0]?.company || 'N/A'}</p>
          </div>
          <div className="p-2 bg-[rgba(34,197,94,0.1)]">
            <TrendingUp size={20} className="text-[#22C55E]" strokeWidth={1.5} />
          </div>
        </div>
      </Card>

      <Card className="bg-[#121212] border border-[#262626] p-4 hover:border-[#404040] duration-75" data-testid="summary-card-signals">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-[10px] uppercase tracking-widest text-[#737373] mb-2">Avg. Signals Triggered</p>
            <p className="mono text-2xl font-bold text-[#0055FF]">{avgSignals}/8</p>
            <p className="text-xs text-[#A3A3A3] mt-1">Multi-signal analysis</p>
          </div>
          <div className="p-2 bg-[rgba(0,85,255,0.1)]">
            <Activity size={20} className="text-[#0055FF]" strokeWidth={1.5} />
          </div>
        </div>
      </Card>

      <Card className="bg-[#121212] border border-[#262626] p-4 hover:border-[#404040] duration-75" data-testid="summary-card-sector">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-[10px] uppercase tracking-widest text-[#737373] mb-2">Top Sector</p>
            <p className="text-xl font-bold text-white">{topSector}</p>
            <p className="text-xs text-[#A3A3A3] mt-1">{sectorDistribution[topSector] || 0} candidates</p>
          </div>
          <div className="p-2 bg-[rgba(234,179,8,0.1)]">
            <Building2 size={20} className="text-[#EAB308]" strokeWidth={1.5} />
          </div>
        </div>
      </Card>
    </div>
  );
};

const Activity = ({ size, className, strokeWidth }) => (
  <svg
    xmlns="http://www.w3.org/2000/svg"
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth={strokeWidth}
    strokeLinecap="round"
    strokeLinejoin="round"
    className={className}
  >
    <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
  </svg>
);

export default SummaryCards;
