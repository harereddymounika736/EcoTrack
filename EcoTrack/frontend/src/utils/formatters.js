export function formatKg(value, decimals = 2) {
  const num = Number(value || 0);
  if (!Number.isFinite(num)) return '0.00';
  return num.toLocaleString(undefined, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

export function todayISO() {
  const now = new Date();
  const offset = now.getTimezoneOffset();
  const local = new Date(now.getTime() - offset * 60 * 1000);
  return local.toISOString().slice(0, 10);
}

export const CATEGORY_META = {
  transport: {
    label: 'Transport',
    color: '#16a34a',
    bgClass: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  },
  food: {
    label: 'Food',
    color: '#0d9488',
    bgClass: 'bg-teal-50 text-teal-700 border-teal-200',
  },
  electricity: {
    label: 'Electricity',
    color: '#d97706',
    bgClass: 'bg-amber-50 text-amber-700 border-amber-200',
  },
  general: {
    label: 'General',
    color: '#475569',
    bgClass: 'bg-slate-50 text-slate-700 border-slate-200',
  },
};

export function formatDateShort(isoDate) {
  if (!isoDate) return '';
  const parts = isoDate.slice(0, 10).split('-');
  if (parts.length !== 3) return isoDate;
  const date = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
  return date.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
}

export function exportEntriesToCSV(entries, filename = 'ecotrack-emissions.csv') {
  const headers = [
    'Date',
    'Category',
    'Activity',
    'Quantity',
    'Unit',
    'Emissions (kg CO2e)',
    'Factor Used',
    'Method',
    'Source',
    'Note',
  ];

  const escape = (val) => {
    const str = String(val ?? '');
    if (str.includes(',') || str.includes('"') || str.includes('\n')) {
      return `"${str.replace(/"/g, '""')}"`;
    }
    return str;
  };

  const rows = entries.map((e) => [
    e.date,
    e.category,
    e.label,
    e.quantity,
    e.unit,
    e.emissions_kg,
    e.factor_used ?? '',
    e.calculation_method,
    e.source,
    e.user_note || '',
  ]);

  const csv = [headers, ...rows].map((row) => row.map(escape).join(',')).join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', filename);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
