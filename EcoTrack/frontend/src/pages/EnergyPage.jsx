import React, { useEffect, useMemo, useState } from 'react';
import { Zap, Calculator, CheckCircle2, Gauge, Layers, Lightbulb } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import StatCard from '../components/StatCard';
import FactorPreviewCard from '../components/FactorPreviewCard';
import ActivityTable from '../components/ActivityTable';
import LoadingSpinner from '../components/LoadingSpinner';
import Toast from '../components/Toast';
import { formatKg, todayISO } from '../utils/formatters';

export default function EnergyPage() {
  const { user } = useAuth();
  const [factors, setFactors] = useState({});
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [preview, setPreview] = useState(null);
  const [previewError, setPreviewError] = useState('');
  const [feedback, setFeedback] = useState(null);

  const [form, setForm] = useState({
    kwh: '',
    region: user?.electricity_region || 'IN',
    state: '',
    date: todayISO(),
    note: '',
  });

  useEffect(() => {
    if (user?.electricity_region) {
      setForm((prev) => ({ ...prev, region: user.electricity_region }));
    }
  }, [user?.electricity_region]);

  const loadData = async () => {
    setLoading(true);
    try {
      const [factorRes, listRes] = await Promise.all([
        api.getFactors(),
        api.listEmissions({ category: 'electricity' }),
      ]);
      setFactors(factorRes.factors?.electricity || {});
      setEntries(listRes.entries || []);
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Unable to load energy data.' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const payload = useMemo(
    () => ({
      category: 'electricity',
      kwh: form.kwh,
      region: form.region,
      state: form.state,
      date: form.date,
      note: form.note,
    }),
    [form]
  );

  const handlePreview = async () => {
    setPreviewError('');
    setPreview(null);
    try {
      const res = await api.calculatePreview(payload);
      setPreview(res.calculation);
    } catch (err) {
      setPreviewError(err.message);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFeedback(null);
    setPreviewError('');
    setSubmitting(true);
    try {
      const res = await api.createEmission(payload);
      setPreview(res.entry);
      setEntries((prev) => [res.entry, ...prev]);
      setFeedback({
        type: 'success',
        message: `Saved ${res.entry.quantity} kWh (${res.entry.label}): ${formatKg(res.entry.emissions_kg)} kg CO₂e added.`,
      });
      setForm((p) => ({ ...p, kwh: '', note: '' }));
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Could not save electricity entry.' });
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteEmission(id);
      setEntries((prev) => prev.filter((item) => item.id !== id));
      setFeedback({ type: 'info', message: 'Electricity entry deleted.' });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message });
    }
  };

  const totalKg = entries.reduce((sum, e) => sum + Number(e.emissions_kg || 0), 0);
  const totalKwh = entries.reduce((sum, e) => sum + Number(e.quantity || 0), 0);

  if (loading) {
    return <LoadingSpinner label="Loading household energy tracker..." />;
  }

  return (
    <div className="space-y-6">
      {/* Category KPIs */}
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          title="Energy Emissions"
          value={formatKg(totalKg, 1)}
          unit="kg CO₂e"
          subtitle="Grid electricity logged"
          icon={Zap}
          accent="amber"
        />
        <StatCard
          title="Total Electricity"
          value={formatKg(totalKwh, 1)}
          unit="kWh"
          subtitle="Units recorded"
          icon={Gauge}
          accent="emerald"
        />
        <StatCard
          title="Readings Logged"
          value={entries.length}
          unit="entries"
          subtitle="Saved to your account"
          icon={Layers}
          accent="slate"
        />
      </div>

      {feedback && (
        <Toast
          type={feedback.type}
          message={feedback.message}
          onClose={() => setFeedback(null)}
        />
      )}

      {/* Main form & factor card */}
      <div className="grid gap-6 lg:grid-cols-3">
        <form onSubmit={handleSubmit} className="eco-card space-y-5 p-6 lg:col-span-2">
          <div className="flex items-center gap-2.5 border-b border-slate-100 pb-4">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-50 text-amber-600">
              <Zap className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">Log Electricity Usage</h2>
              <p className="text-xs text-slate-500">
                Enter your daily meter reading or monthly electricity bill in kWh.
              </p>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="e-kwh" className="eco-label">
                Electricity Consumed (kWh)
              </label>
              <input
                id="e-kwh"
                type="number"
                min="0.1"
                max="100000"
                step="0.1"
                required
                value={form.kwh}
                onChange={(e) => setForm({ ...form, kwh: e.target.value })}
                placeholder="e.g. 12.5"
                className="eco-input"
              />
            </div>

            <div>
              <label htmlFor="e-region" className="eco-label">
                Regional Power Grid
              </label>
              <select
                id="e-region"
                value={form.region}
                onChange={(e) => setForm({ ...form, region: e.target.value })}
                className="eco-input"
              >
                {Object.entries(factors).map(([key, meta]) => (
                  <option key={key} value={key}>
                    {meta.label} ({meta.factor} {meta.metric})
                  </option>
                ))}
              </select>
            </div>

            {form.region === 'US' && (
              <div>
                <label htmlFor="e-state" className="eco-label">
                  US State Code (optional)
                </label>
                <input
                  id="e-state"
                  type="text"
                  maxLength={2}
                  placeholder="e.g. CA, NY, TX"
                  value={form.state}
                  onChange={(e) => setForm({ ...form, state: e.target.value.toUpperCase() })}
                  className="eco-input uppercase"
                />
                <p className="mt-1 text-[11px] text-slate-400">
                  Used for live state-level estimates when Carbon Interface API is configured.
                </p>
              </div>
            )}

            <div>
              <label htmlFor="e-date" className="eco-label">
                Date
              </label>
              <input
                id="e-date"
                type="date"
                required
                value={form.date}
                onChange={(e) => setForm({ ...form, date: e.target.value })}
                className="eco-input"
              />
            </div>

            <div className={form.region === 'US' ? 'sm:col-span-2' : ''}>
              <label htmlFor="e-note" className="eco-label">
                Note (optional)
              </label>
              <input
                id="e-note"
                type="text"
                maxLength={240}
                value={form.note}
                onChange={(e) => setForm({ ...form, note: e.target.value })}
                placeholder="e.g. Weekly meter reading"
                className="eco-input"
              />
            </div>
          </div>

          <div className="flex items-start gap-2.5 rounded-xl border border-emerald-100 bg-eco-50/70 p-4 text-xs text-eco-900">
            <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-eco-600" />
            <span>
              <strong>Quick tip:</strong> On Indian electricity bills, 1 &ldquo;unit&rdquo; equals{' '}
              <strong>1 kWh</strong>. Log EV home charging here to avoid double-counting.
            </span>
          </div>

          {previewError && <Toast type="error" message={previewError} />}

          <div className="flex flex-wrap gap-3 pt-1">
            <button type="button" onClick={handlePreview} className="eco-btn-secondary">
              <Calculator className="h-4 w-4" />
              Preview Calculation
            </button>
            <button type="submit" disabled={submitting} className="eco-btn-primary">
              <CheckCircle2 className="h-4 w-4" />
              {submitting ? 'Saving...' : 'Save Energy Entry'}
            </button>
          </div>
        </form>

        <FactorPreviewCard preview={preview} factorMeta={factors[form.region]} />
      </div>

      {/* Energy history table */}
      <div className="eco-card p-6">
        <h2 className="mb-4 text-base font-bold text-slate-900">
          Household Energy History ({entries.length})
        </h2>
        <ActivityTable
          entries={entries}
          onDelete={handleDelete}
          showMethod
          emptyTitle="No electricity entries yet."
          emptySubtitle="Enter your meter reading or monthly bill share above."
        />
      </div>
    </div>
  );
}
