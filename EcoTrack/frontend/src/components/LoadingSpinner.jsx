import React from 'react';
import { Loader2 } from 'lucide-react';

export default function LoadingSpinner({ label = 'Loading...' }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 py-8 text-slate-500">
      <Loader2 className="h-6 w-6 animate-spin text-eco-600" />
      <span className="text-sm font-medium">{label}</span>
    </div>
  );
}
