import React, { useEffect, useMemo, useState } from 'react';
import { Car, Calculator, CheckCircle2, Route, Flame, Layers } from 'lucide-react';
import { api } from '../api/client';
import StatCard from '../components/StatCard';
import FactorPreviewCard from '../components/FactorPreviewCard';
import ActivityTable from '../components/ActivityTable';
import LoadingSpinner from '../components/LoadingSpinner';
import Toast from '../components/Toast';
import { formatKg, todayISO } from '../utils/formatters';

export default function TransportPage() {
  const [factors, setFactors] = useState({});
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [preview, setPreview] = useState(null);
  const [previewError, setPreviewError] = useState('');
  const [feedback, setFeedback] = useState(null);

  const [form, setForm] = useState({
    mode: 'car_petrol',
    distance: '',
    distance_unit: 'km',
    passengers: 1,
    date: todayISO(),
    note: '',
    departure_airport: '',
    destination_airport: '',
    cabin_class: 'economy',
    vehicle_model_id: '',
  });

  const loadData = async () => {
    setLoading(true);
    try {
      const [factorRes, listRes] = await Promise.all([
        api.getFactors(),
        api.listEmissions({ category: 'transport' }),
      ]);
      setFactors(factorRes.factors?.transport || {});
      setEntries(listRes.entries || []);
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Unable to load transportation data.' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const payload = useMemo(
    () => ({
      category: 'transport',
      mode: form.mode,
      distance: form.distance,
      distance_unit: form.distance_unit,
      passengers: Number(form.passengers || 1),
      date: form.date,
      note: form.note,
      departure_airport: form.departure_airport,
      destination_airport: form.destination_airport,
      cabin_class: form.cabin_class,
      vehicle_model_id: form.vehicle_model_id,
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
      setForm((p) => ({
        ...p,
        distance: '',
        note: '',
        departure_airport: '',
        destination_airport: '',
        vehicle_model_id: '',
      }));
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Could not save trip.' });
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteEmission(id);
      setEntries((prev) => prev.filter((item) => item.id !== id));
      setFeedback({ type: 'info', message: 'Transportation activity deleted.' });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message });
    }
  };

  const totalKm = entries.reduce((sum, e) => sum + Number(e.quantity || 0), 0);
  const totalKg = entries.reduce((sum, e) => sum + Number(e.emissions_kg || 0), 0);
  const isFlight = form.mode.startsWith('flight_');
  const isPrivateVehicle = form.mode.startsWith('car_') || form.mode === 'motorcycle';
  const isApiCar = ['car_petrol', 'car_diesel', 'car_hybrid'].includes(form.mode);

  if (loading) {
    return <LoadingSpinner label="Loading transportation tracker..." />;
  }

  return (
    <div className="space-y-6">
      {/* Category KPIs */}
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          title="Transport Emissions"
          value={formatKg(totalKg, 1)}
          unit="kg CO₂e"
          subtitle="All logged trips"
          icon={Car}
          accent="emerald"
        />
        <StatCard
          title="Distance Tracked"
          value={formatKg(totalKm, 1)}
          unit="km"
          subtitle="Converted to km automatically"
          icon={Route}
          accent="teal"
        />
        <StatCard
          title="Trips Logged"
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
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-eco-50 text-eco-700">
              <Car className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">Log a Trip</h2>
              <p className="text-xs text-slate-500">
                Choose your mode of travel, distance, and passengers.
              </p>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label htmlFor="t-mode" className="eco-label">
                Transportation Mode
              </label>
              <select
                id="t-mode"
                value={form.mode}
                onChange={(e) => setForm({ ...form, mode: e.target.value })}
                className="eco-input"
              >
                {Object.entries(factors).map(([key, meta]) => (
                  <option key={key} value={key}>
                    {meta.label} ({meta.factor} kg CO₂e/{meta.unit})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="t-distance" className="eco-label">
                Distance Travelled
              </label>
              <input
                id="t-distance"
                type="number"
                min="0.1"
                max="50000"
                step="0.1"
                required
                value={form.distance}
                onChange={(e) => setForm({ ...form, distance: e.target.value })}
                placeholder="e.g. 18.5"
                className="eco-input"
              />
            </div>

            <div>
              <label htmlFor="t-unit" className="eco-label">
                Distance Unit
              </label>
              <select
                id="t-unit"
                value={form.distance_unit}
                onChange={(e) => setForm({ ...form, distance_unit: e.target.value })}
                className="eco-input"
              >
                <option value="km">Kilometers (km)</option>
                <option value="mi">Miles (mi)</option>
              </select>
            </div>

            <div>
              <label htmlFor="t-passengers" className="eco-label">
                {isPrivateVehicle ? 'Passengers (splits vehicle emissions)' : 'Passengers'}
              </label>
              <input
                id="t-passengers"
                type="number"
                min="1"
                max="50"
                required
                value={form.passengers}
                onChange={(e) => setForm({ ...form, passengers: e.target.value })}
                className="eco-input"
              />
            </div>

            <div>
              <label htmlFor="t-date" className="eco-label">
                Date
              </label>
              <input
                id="t-date"
                type="date"
                required
                value={form.date}
                onChange={(e) => setForm({ ...form, date: e.target.value })}
                className="eco-input"
              />
            </div>
          </div>

          {isFlight && (
            <div className="rounded-xl border border-emerald-100 bg-eco-50/60 p-4">
              <p className="mb-3 flex items-center gap-1.5 text-xs font-semibold text-eco-800">
                <Flame className="h-3.5 w-3.5" />
                Optional IATA Codes (used when Carbon Interface API is configured)
              </p>
              <div className="grid gap-3 sm:grid-cols-3">
                <input
                  type="text"
                  maxLength={3}
                  placeholder="From (e.g. DEL)"
                  value={form.departure_airport}
                  onChange={(e) =>
                    setForm({ ...form, departure_airport: e.target.value.toUpperCase() })
                  }
                  className="eco-input uppercase"
                />
                <input
                  type="text"
                  maxLength={3}
                  placeholder="To (e.g. BOM)"
                  value={form.destination_airport}
                  onChange={(e) =>
                    setForm({ ...form, destination_airport: e.target.value.toUpperCase() })
                  }
                  className="eco-input uppercase"
                />
                <select
                  value={form.cabin_class}
                  onChange={(e) => setForm({ ...form, cabin_class: e.target.value })}
                  className="eco-input"
                >
                  <option value="economy">Economy</option>
                  <option value="premium">Premium Economy</option>
                  <option value="business">Business</option>
                  <option value="first">First</option>
                </select>
              </div>
            </div>
          )}

          {isApiCar && (
            <div className="rounded-xl border border-sky-100 bg-sky-50/50 p-4">
              <label htmlFor="t-vehicle-model" className="eco-label text-sky-900">
                Optional Carbon Interface Vehicle Model ID
              </label>
              <input
                id="t-vehicle-model"
                type="text"
                placeholder="Paste vehicle_model_id for live API estimate (optional)"
                value={form.vehicle_model_id}
                onChange={(e) => setForm({ ...form, vehicle_model_id: e.target.value.trim() })}
                className="eco-input"
              />
              <p className="mt-1 text-[11px] text-slate-500">
                Leave empty to use the documented local DEFRA/DESNZ average factor.
              </p>
            </div>
          )}

          <div>
            <label htmlFor="t-note" className="eco-label">
              Trip Note (optional)
            </label>
            <input
              id="t-note"
              type="text"
              maxLength={240}
              value={form.note}
              onChange={(e) => setForm({ ...form, note: e.target.value })}
              placeholder="e.g. Morning commute to college"
              className="eco-input"
            />
          </div>

          {previewError && <Toast type="error" message={previewError} />}

          <div className="flex flex-wrap gap-3 pt-1">
            <button type="button" onClick={handlePreview} className="eco-btn-secondary">
              <Calculator className="h-4 w-4" />
              Preview Calculation
            </button>
            <button type="submit" disabled={submitting} className="eco-btn-primary">
              <CheckCircle2 className="h-4 w-4" />
              {submitting ? 'Saving...' : 'Save Trip'}
            </button>
          </div>
        </form>

        <FactorPreviewCard preview={preview} factorMeta={factors[form.mode]} />
      </div>

      {/* Transportation history table */}
      <div className="eco-card p-6">
        <h2 className="mb-4 text-base font-bold text-slate-900">
          Transportation History ({entries.length})
        </h2>
        <ActivityTable
          entries={entries}
          onDelete={handleDelete}
          showMethod
          emptyTitle="No transportation entries yet."
          emptySubtitle="Log a commute, bus ride, flight, or bicycle trip above."
        />
      </div>
    </div>
  );
}
