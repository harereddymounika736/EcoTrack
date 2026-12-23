import React from 'react';
import { Leaf } from 'lucide-react';

export default function Footer() {
  return (
    <footer className="mt-16 border-t border-emerald-100 bg-white">
      <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 py-8 text-center sm:flex-row sm:px-6 sm:text-left lg:px-8">
        <div className="flex items-center gap-2">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-eco-600 text-white">
            <Leaf className="h-4 w-4" />
          </div>
          <span className="text-sm font-bold text-slate-800">EcoTrack</span>
          <span className="text-xs text-slate-400">
            · AI-Powered Personal Carbon Footprint Monitor
          </span>
        </div>
        <p className="text-xs text-slate-500">
          Factors sourced from UK DESNZ/DEFRA (2024), Poore &amp; Nemecek (2018 / OWID),
          India CEA v20.0 (FY 2023–24), and US EPA eGRID.
        </p>
      </div>
    </footer>
  );
}
