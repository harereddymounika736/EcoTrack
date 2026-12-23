import React, { useEffect, useMemo, useState } from 'react';
import { UtensilsCrossed, Calculator, CheckCircle2, Scale, Layers } from 'lucide-react';
import { api } from '../api/client';
import StatCard from '../components/StatCard';
import FactorPreviewCard from '../components/FactorPreviewCard';
import ActivityTable from '../components/ActivityTable';
import LoadingSpinner from '../components/LoadingSpinner';
import Toast from '../components/Toast';
import { formatKg, todayISO } from '../utils/formatters';

export default function FoodPage() {
  const [factors, setFactors] = useState({});
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [preview, setPreview] = useState(null);
  const [previewError, setPreviewError] = useState('');
  const [feedback, setFeedback] = useState(null);

  const [form, setForm] = useState({
    food_type: 'rice',
    quantity: '',
    unit: 'g',
    date: todayISO(),
    note: '',
  });

  const loadData = async () => {
    setLoading(true);
    try {
      const [factorRes, listRes] = await Promise.all([
        api.getFactors(),
        api.listEmissions({ category: 'food' }),
      ]);
      setFactors(factorRes.factors?.food || {});
      setEntries(listRes.entries || []);
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Unable to load food tracking data.' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Group food items nicely inside the select dropdown
  const groupedFoods = useMemo(() => {
    const groups = {};
    Object.entries(factors).forEach(([key, meta]) => {
      const g = meta.group || 'Other';
      if (!groups[g]) groups[g] = [];
      groups[g].push({ key, ...meta });
    });
    return groups;
  }, [factors]);

  const payload = useMemo(
    () => ({
      category: 'food',
      food_type: form.food_type,
      quantity: form.quantity,
      unit: form.unit,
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
        message: `Saved ${res.entry.label}: ${formatKg(res.entry.emissions_kg)} kg CO₂e added.`,
      });
      setForm((p) => ({ ...p, quantity: '', note: '' }));
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Could not save food entry.' });
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteEmission(id);
      setEntries((prev) => prev.filter((item) => item.id !== id));
      setFeedback({ type: 'info', message: 'Food entry deleted.' });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message });
    }
  };

  const totalKg = entries.reduce((sum, e) => sum + Number(e.emissions_kg || 0), 0);
  const totalWeightKg = entries.reduce((sum, e) => sum + Number(e.quantity || 0), 0);
  const selectedMeta = factors[form.food_type];

  if (loading) {
    return <LoadingSpinner label="Loading food consumption tracker..." />;
  }

  return (
    <div className="space-y-6">
      {/* Category KPIs */}
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          title="Food Emissions"
          value={formatKg(totalKg, 1)}
          unit="kg CO₂e"
          subtitle="Full supply-chain lifecycle"
          icon={UtensilsCrossed}
          accent="teal"
        />
        <StatCard
          title="Total Food Logged"
          value={formatKg(totalWeightKg, 2)}
          unit="kg"
          subtitle="Grams converted automatically"
          icon={Scale}
          accent="emerald"
        />
        <StatCard
          title="Meal Entries"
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
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
              <UtensilsCrossed className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">Log Food Consumption</h2>
              <p className="text-xs text-slate-500">
                Select from 24 documented food items and enter the weight consumed.
              </p>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label htmlFor="f-type" className="eco-label">
                Food Item
              </label>
              <select
                id="f-type"
                value={form.food_type}
                onChange={(e) => setForm({ ...form, food_type: e.target.value })}
                className="eco-input"
              >
                {Object.entries(groupedFoods).map(([group, items]) => (
                  <optgroup key={group} label={group}>
                    {items.map((item) => (
                      <option key={item.key} value={item.key}>
                        {item.label} — {item.factor} kg CO₂e/kg
                      </option>
                    ))}
                  </optgroup>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="f-qty" className="eco-label">
                Quantity Consumed
              </label>
              <input
                id="f-qty"
                type="number"
                min="0.01"
                max={form.unit === 'g' ? 50000 : 50}
                step="any"
                required
                value={form.quantity}
                onChange={(e) => setForm({ ...form, quantity: e.target.value })}
                placeholder={form.unit === 'g' ? 'e.g. 250' : 'e.g. 0.5'}
                className="eco-input"
              />
            </div>

            <div>
              <label htmlFor="f-unit" className="eco-label">
                Weight Unit
              </label>
              <select
                id="f-unit"
                value={form.unit}
                onChange={(e) => setForm({ ...form, unit: e.target.value })}
                className="eco-input"
              >
                <option value="g">Grams (g)</option>
                <option value="kg">Kilograms (kg)</option>
              </select>
            </div>

            <div>
              <label htmlFor="f-date" className="eco-label">
                Date
              </label>
              <input
                id="f-date"
                type="date"
                required
                value={form.date}
                onChange={(e) => setForm({ ...form, date: e.target.value })}
                className="eco-input"
              />
            </div>

            <div>
              <label htmlFor="f-note" className="eco-label">
                Meal / Note (optional)
              </label>
              <input
                id="f-note"
                type="text"
                maxLength={240}
                value={form.note}
                onChange={(e) => setForm({ ...form, note: e.target.value })}
                placeholder="e.g. Lunch bowl"
                className="eco-input"
              />
            </div>
          </div>

          {selectedMeta && (
            <div className="rounded-xl border border-teal-100 bg-teal-50/50 p-4">
              <div className="mb-1.5 flex items-center justify-between text-xs font-semibold text-teal-900">
                <span>Carbon intensity of {selectedMeta.label}</span>
                <span>{selectedMeta.factor} kg CO₂e / kg</span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-white">
                <div
                  className={`h-full rounded-full transition-all duration-300 ${
                    selectedMeta.factor >= 20
                      ? 'bg-red-500'
                      : selectedMeta.factor >= 5
                        ? 'bg-amber-500'
                        : 'bg-eco-500'
                  }`}
                  style={{ width: `${Math.min(100, Math.max(3, (selectedMeta.factor / 99.48) * 100))}%` }}
                />
              </div>
              <p className="mt-1.5 text-[11px] text-teal-800/80">
                Scaled relative to highest-impact food in dataset (Beef, beef herd: 99.48 kg CO₂e/kg).
              </p>
            </div>
          )}

          {previewError && <Toast type="error" message={previewError} />}

          <div className="flex flex-wrap gap-3 pt-1">
            <button type="button" onClick={handlePreview} className="eco-btn-secondary">
              <Calculator className="h-4 w-4" />
              Preview Calculation
            </button>
            <button type="submit" disabled={submitting} className="eco-btn-primary">
              <CheckCircle2 className="h-4 w-4" />
              {submitting ? 'Saving...' : 'Save Food Entry'}
            </button>
          </div>
        </form>

        <FactorPreviewCard preview={preview} factorMeta={selectedMeta} />
      </div>

      {/* Food history table */}
      <div className="eco-card p-6">
        <h2 className="mb-4 text-base font-bold text-slate-900">
          Food Consumption History ({entries.length})
        </h2>
        <ActivityTable
          entries={entries}
          onDelete={handleDelete}
          emptyTitle="No food entries yet."
          emptySubtitle="Log a meal or ingredient above to see its lifecycle carbon footprint."
        />
      </div>
    </div>
  );
}
