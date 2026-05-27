import React, { useState } from 'react';
import { format } from 'date-fns';
import axios from 'axios';
import { toast } from 'sonner';
import { Calendar, Search, TrendingUp, Activity, AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Calendar as CalendarComponent } from '@/components/ui/calendar';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Card } from '@/components/ui/card';
import SummaryCards from '@/components/SummaryCards';
import CandidatesTable from '@/components/CandidatesTable';
import { cn } from '@/lib/utils';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const Scanner = () => {
  const [date, setDate] = useState(new Date());
  const [scanning, setScanning] = useState(false);
  const [scanData, setScanData] = useState(null);
  const [calendarOpen, setCalendarOpen] = useState(false);

  const handleScan = async () => {
    try {
      setScanning(true);
      toast.info('Scanning markets for gap-up candidates...');

      const formattedDate = format(date, 'yyyy-MM-dd');
      const response = await axios.post(`${API}/scanner/scan`, {
        date: formattedDate,
        market: 'both'
      });

      setScanData(response.data);
      if (response.data.total_candidates === 0) {
        toast.warning('No result filings found for this date');
      } else {
        toast.success(`Found ${response.data.total_candidates} gap-up candidates from ${response.data.raw_company_count} filings`);
      }
    } catch (error) {
      console.error('Scan error:', error);
      toast.error('Failed to scan. Please try again.');
    } finally {
      setScanning(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0A0A0A] relative overflow-hidden">
      {/* Background texture */}
      <div 
        className="fixed inset-0 opacity-20 pointer-events-none mix-blend-overlay"
        style={{
          backgroundImage: 'url(https://static.prod-images.emergentagent.com/jobs/8e356ffe-d26f-47f8-a2f6-1b911f149c1c/images/82e31a88b5b53be63cf6379cb4031772e27f702b054364c8836532bea5b05ece.png)',
          backgroundSize: 'cover',
          backgroundPosition: 'center'
        }}
      />

      {/* Header */}
      <header className="border-b border-[#262626] bg-[#121212] relative z-10">
        <div className="max-w-[1920px] mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <img 
              src="https://static.prod-images.emergentagent.com/jobs/8e356ffe-d26f-47f8-a2f6-1b911f149c1c/images/24884968a84d85e064abd71065b4e67ca0ba305e5808227bb11ab82b5c4c26b7.png"
              alt="Logo"
              className="h-8"
            />
            <div>
              <h1 className="heading text-2xl font-bold text-white tracking-tight" data-testid="app-title">Gap-Up Scanner</h1>
              <p className="text-xs text-[#737373] uppercase tracking-widest">BSE / NSE Markets</p>
            </div>
          </div>
          <div className="flex items-center gap-2 text-xs text-[#737373]">
            <Activity size={14} />
            <span className="mono">LIVE</span>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-[1920px] mx-auto px-6 py-6 relative z-10">
        {/* Control Bar */}
        <Card className="bg-[#121212] border border-[#262626] p-4 mb-6" data-testid="control-bar">
          <div className="flex items-center gap-4">
            <div className="flex-1">
              <label className="text-[10px] uppercase tracking-widest text-[#737373] mb-2 block">Result Date</label>
              <Popover open={calendarOpen} onOpenChange={setCalendarOpen}>
                <PopoverTrigger asChild>
                  <Button
                    variant="outline"
                    className={cn(
                      "w-full justify-start text-left font-normal bg-[#0A0A0A] border-[#262626] text-white hover:bg-[#1A1A1A] hover:border-[#404040] duration-75",
                      !date && "text-[#737373]"
                    )}
                    data-testid="date-picker-button"
                  >
                    <Calendar className="mr-2 h-4 w-4" />
                    <span className="mono text-sm">{date ? format(date, 'PPP') : 'Pick a date'}</span>
                  </Button>
                </PopoverTrigger>
                <PopoverContent className="w-auto p-0 bg-[#121212] border-[#262626]" align="start">
                  <CalendarComponent
                    mode="single"
                    selected={date}
                    onSelect={(newDate) => {
                      setDate(newDate);
                      setCalendarOpen(false);
                    }}
                    initialFocus
                    className="bg-[#121212] text-white"
                  />
                </PopoverContent>
              </Popover>
            </div>

            <div className="flex-shrink-0 pt-6">
              <Button
                onClick={handleScan}
                disabled={scanning}
                className={cn(
                  "bg-white text-black hover:bg-[#E5E5E5] duration-75 px-8 font-medium",
                  scanning && "scanning"
                )}
                data-testid="scan-button"
              >
                <Search className="mr-2 h-4 w-4" />
                {scanning ? 'SCANNING...' : 'SCAN MARKETS'}
              </Button>
            </div>
          </div>
        </Card>

        {/* Results */}
        {scanData && scanData.total_candidates > 0 && (
          <>
            {/* Summary Cards */}
            <SummaryCards data={scanData} />

            {/* Candidates Table */}
            <Card className="bg-[#121212] border border-[#262626] p-6">
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <h2 className="heading text-xl font-bold text-white tracking-tight" data-testid="results-title">
                    📊 Top {scanData.total_candidates} Gap Up Candidates
                  </h2>
                  <p className="text-xs text-[#737373] mt-1">
                    {format(new Date(scanData.scan_date), 'MMMM dd, yyyy')} — {scanData.raw_company_count > 0 ? `${scanData.raw_company_count} companies filed results` : 'Q4 FY26 Results'}
                  </p>
                </div>
                <div className="flex flex-col items-end gap-2">
                  <div
                    className={`flex items-center gap-2 px-3 py-1 border ${
                      scanData.data_source?.includes('Live')
                        ? 'bg-[rgba(34,197,94,0.1)] border-[#22C55E]'
                        : 'bg-[rgba(234,179,8,0.1)] border-[#EAB308]'
                    }`}
                    data-testid="data-source-badge"
                  >
                    <Activity
                      size={14}
                      className={scanData.data_source?.includes('Live') ? 'text-[#22C55E]' : 'text-[#EAB308]'}
                    />
                    <span
                      className={`text-xs mono ${
                        scanData.data_source?.includes('Live') ? 'text-[#22C55E]' : 'text-[#EAB308]'
                      }`}
                    >
                      {scanData.data_source || 'UNKNOWN'}
                    </span>
                  </div>
                  <div className="flex items-center gap-2 px-3 py-1 bg-[rgba(59,130,246,0.1)] border border-[#3B82F6]">
                    <TrendingUp size={14} className="text-[#3B82F6]" />
                    <span className="text-xs text-[#3B82F6] mono">AI ANALYZED</span>
                  </div>
                </div>
              </div>

              <CandidatesTable candidates={scanData.candidates} />

              {/* Disclaimer */}
              <div className="mt-6 p-4 bg-[rgba(239,68,68,0.1)] border border-[#EF4444]">
                <div className="flex gap-3">
                  <AlertCircle size={16} className="text-[#EF4444] flex-shrink-0 mt-0.5" />
                  <div className="text-xs text-[#A3A3A3] leading-relaxed">
                    <p className="font-medium text-white mb-2">⚠️ Disclaimer & Caveats:</p>
                    <ul className="space-y-1 list-disc list-inside">
                      <li>Results are being announced during/after market hours — actual numbers will change this ranking significantly</li>
                      <li>Gap up potential depends on actual results vs estimates; always verify before trading</li>
                      <li>This is analytical assessment powered by AI, not investment advice — please consult your broker</li>
                      <li>Multi-signal analysis includes: peer beats, sector momentum, analyst upgrades, volume buildup, order wins, FII/DII flows, technical setup, and macro tailwinds</li>
                    </ul>
                  </div>
                </div>
              </div>
            </Card>
          </>
        )}

        {/* No filings found state */}
        {scanData && scanData.total_candidates === 0 && (
          <Card className="bg-[#121212] border border-[#EAB308] p-12 text-center" data-testid="no-filings-card">
            <div className="max-w-lg mx-auto">
              <AlertCircle className="h-12 w-12 text-[#EAB308] mx-auto mb-4" />
              <h3 className="heading text-lg font-medium text-white mb-2">No Result Filings For This Date</h3>
              <p className="text-sm text-[#A3A3A3] leading-relaxed mb-4">
                No companies have filed board-meeting notices with NSE or BSE to declare results on{' '}
                <span className="mono text-white">{format(new Date(scanData.scan_date), 'PPP')}</span>.
              </p>
              <p className="text-xs text-[#737373]">
                Indian companies typically file their result-announcement schedule 7–14 days in advance.
                Try a date closer to today, or check back later for upcoming filings.
              </p>
              <div className="mt-6 flex items-center justify-center gap-2 px-3 py-1 mx-auto w-fit bg-[rgba(234,179,8,0.1)] border border-[#EAB308]">
                <Activity size={14} className="text-[#EAB308]" />
                <span className="text-xs text-[#EAB308] mono">SOURCE: {scanData.data_source}</span>
              </div>
            </div>
          </Card>
        )}

        {/* Empty State */}
        {!scanData && !scanning && (
          <Card className="bg-[#121212] border border-[#262626] p-12 text-center">
            <div className="max-w-md mx-auto">
              <Search className="h-12 w-12 text-[#262626] mx-auto mb-4" />
              <h3 className="heading text-lg font-medium text-white mb-2">Ready to Scan</h3>
              <p className="text-sm text-[#737373]">
                Select a result announcement date and click "SCAN MARKETS" to discover gap-up candidates using AI-powered multi-signal analysis.
              </p>
            </div>
          </Card>
        )}
      </main>
    </div>
  );
};

export default Scanner;
