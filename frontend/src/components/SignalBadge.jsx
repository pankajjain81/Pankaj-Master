import React from 'react';
import { Check, X } from 'lucide-react';

const SignalBadge = ({ label, active }) => {
  return (
    <div
      className={`flex items-center gap-2 p-2 border ${
        active
          ? 'bg-[rgba(34,197,94,0.1)] border-[#22C55E]'
          : 'bg-[#121212] border-[#262626]'
      }`}
      data-testid={`signal-${label.toLowerCase().replace(/\s+/g, '-')}`}
    >
      {active ? (
        <Check size={12} className="text-[#22C55E]" strokeWidth={2} />
      ) : (
        <X size={12} className="text-[#737373]" strokeWidth={2} />
      )}
      <span className={`text-[10px] ${active ? 'text-[#22C55E]' : 'text-[#737373]'}`}>
        {label}
      </span>
    </div>
  );
};

export default SignalBadge;
