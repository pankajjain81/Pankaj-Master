import React, { useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';
import SignalBadge from '@/components/SignalBadge';

const CandidatesTable = ({ candidates }) => {
  const [sortBy, setSortBy] = useState('rank');
  const [sortOrder, setSortOrder] = useState('asc');
  const [expandedRow, setExpandedRow] = useState(null);

  const handleSort = (column) => {
    if (sortBy === column) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortBy(column);
      setSortOrder('asc');
    }
  };

  const sortedCandidates = [...candidates].sort((a, b) => {
    let aVal = a[sortBy];
    let bVal = b[sortBy];

    if (sortBy === 'estimated_gap_up') {
      // Extract percentage numbers for sorting
      aVal = parseFloat(a.estimated_gap_up.match(/\d+/)?.[0] || 0);
      bVal = parseFloat(b.estimated_gap_up.match(/\d+/)?.[0] || 0);
    }

    if (aVal < bVal) return sortOrder === 'asc' ? -1 : 1;
    if (aVal > bVal) return sortOrder === 'asc' ? 1 : -1;
    return 0;
  });

  const toggleRow = (rank) => {
    setExpandedRow(expandedRow === rank ? null : rank);
  };

  const countActiveSignals = (signals) => {
    return Object.values(signals).filter(Boolean).length;
  };

  return (
    <div className="overflow-x-auto">
      <table className="w-full" data-testid="candidates-table">
        <thead>
          <tr className="border-b border-[#262626]">
            <th className="text-left p-3 text-[10px] uppercase tracking-widest text-[#737373] font-medium">
              <button onClick={() => handleSort('rank')} className="hover:text-white duration-75">
                #
              </button>
            </th>
            <th className="text-left p-3 text-[10px] uppercase tracking-widest text-[#737373] font-medium">
              <button onClick={() => handleSort('company')} className="hover:text-white duration-75">
                Company
              </button>
            </th>
            <th className="text-left p-3 text-[10px] uppercase tracking-widest text-[#737373] font-medium">
              Key Catalyst
            </th>
            <th className="text-left p-3 text-[10px] uppercase tracking-widest text-[#737373] font-medium">
              <button onClick={() => handleSort('estimated_gap_up')} className="hover:text-white duration-75">
                Est. Gap Up
              </button>
            </th>
            <th className="text-left p-3 text-[10px] uppercase tracking-widest text-[#737373] font-medium">
              Signals
            </th>
            <th className="text-left p-3 text-[10px] uppercase tracking-widest text-[#737373] font-medium">
              <button onClick={() => handleSort('sector')} className="hover:text-white duration-75">
                Sector
              </button>
            </th>
            <th className="text-center p-3 text-[10px] uppercase tracking-widest text-[#737373] font-medium">
              Details
            </th>
          </tr>
        </thead>
        <tbody>
          {sortedCandidates.map((candidate) => (
            <React.Fragment key={candidate.rank}>
              <tr 
                className="border-b border-[#262626] hover:bg-[#1A1A1A] duration-75 cursor-pointer"
                onClick={() => toggleRow(candidate.rank)}
                data-testid={`candidate-row-${candidate.rank}`}
              >
                <td className="p-3">
                  <span className="mono text-sm text-white font-medium">{candidate.rank}</span>
                </td>
                <td className="p-3">
                  <div>
                    <p className="text-sm text-white font-medium">{candidate.company}</p>
                    <p className="mono text-xs text-[#737373]">{candidate.symbol}</p>
                  </div>
                </td>
                <td className="p-3">
                  <p className="text-xs text-[#A3A3A3] leading-relaxed max-w-md">
                    {candidate.key_catalyst.length > 120
                      ? `${candidate.key_catalyst.substring(0, 120)}...`
                      : candidate.key_catalyst}
                  </p>
                </td>
                <td className="p-3">
                  <span className="mono text-sm font-bold text-[#22C55E]">
                    {candidate.estimated_gap_up}
                  </span>
                </td>
                <td className="p-3">
                  <div className="flex items-center gap-1">
                    <span className="mono text-sm text-white">{countActiveSignals(candidate.signals)}/8</span>
                    <div className="w-12 h-1 bg-[#262626] relative overflow-hidden">
                      <div
                        className="absolute left-0 top-0 h-full bg-[#0055FF]"
                        style={{ width: `${(countActiveSignals(candidate.signals) / 8) * 100}%` }}
                      />
                    </div>
                  </div>
                </td>
                <td className="p-3">
                  <span className="text-xs text-[#A3A3A3]">{candidate.sector}</span>
                </td>
                <td className="p-3 text-center">
                  {expandedRow === candidate.rank ? (
                    <ChevronUp size={16} className="text-[#737373] mx-auto" />
                  ) : (
                    <ChevronDown size={16} className="text-[#737373] mx-auto" />
                  )}
                </td>
              </tr>

              {/* Expanded Row */}
              {expandedRow === candidate.rank && (
                <tr className="border-b border-[#262626] bg-[#0A0A0A]">
                  <td colSpan={7} className="p-4">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      <div>
                        <p className="text-[10px] uppercase tracking-widest text-[#737373] mb-3">Full Catalyst Analysis</p>
                        <p className="text-sm text-[#A3A3A3] leading-relaxed">{candidate.key_catalyst}</p>
                        {candidate.market_cap && (
                          <div className="mt-3 inline-block px-2 py-1 bg-[#262626] border border-[#404040]">
                            <span className="text-xs text-white mono">{candidate.market_cap}</span>
                          </div>
                        )}
                      </div>
                      <div>
                        <p className="text-[10px] uppercase tracking-widest text-[#737373] mb-3">Signal Breakdown</p>
                        <div className="grid grid-cols-2 gap-2">
                          <SignalBadge label="Peer Beats" active={candidate.signals.peer_beats} />
                          <SignalBadge label="Sector Momentum" active={candidate.signals.sector_momentum} />
                          <SignalBadge label="Analyst Upgrades" active={candidate.signals.analyst_upgrades} />
                          <SignalBadge label="Volume Buildup" active={candidate.signals.volume_buildup} />
                          <SignalBadge label="Order Wins" active={candidate.signals.order_wins} />
                          <SignalBadge label="FII/DII Flows" active={candidate.signals.fii_dii_flows} />
                          <SignalBadge label="Technical Setup" active={candidate.signals.technical_setup} />
                          <SignalBadge label="Macro Tailwind" active={candidate.signals.macro_tailwind} />
                        </div>
                      </div>
                    </div>
                  </td>
                </tr>
              )}
            </React.Fragment>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default CandidatesTable;
