import React, { useEffect, useMemo, useState } from 'react';
import {
  Car,
  UtensilsCrossed,
  Zap,
  Calculator,
  CheckCircle2,
  Info,
  Trash2,
} from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import LoadingSpinner from '../components/LoadingSpinner';
import Toast from '../components/Toast';
import { formatDateShort, formatKg, todayISO } from '../utils/formatters';

const TABS = [
  { id: 'transport', label: 'Transportation', icon: Car },
  { id: 'food', label: 'Food Consumption', icon: UtensilsCrossed },
  { id: 'electricity', label: 'Household Electricity', icon: Zap },
];

export default function TrackPage() {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState('transport');
  const [factors, setFactors] = useState(null);
  const [recentEntries, setRecentEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [preview, setPreview] = useState(null);
  const [previewError, setPreviewError] = useState('');
  const [feedback, setFeedback] = useState(null);

  // Category forms
  const [transportForm, setTransportForm] = useState({
    mode: 'car_petrol',
    distance: '',
    distance_unit: 'km',
    passengers: 1,
    date: todayISO(),
    note: '',
    departure_airport: '',
    destination_airport: '',
    cabin_class: 'economy',
  });

  const [foodForm, setFoodForm] = useState({
    food_type: 'rice',
    quantity: '',
    unit: 'g',
    date: todayISO(),
    note: '',
  });

  const [elecForm, setElecForm] = useState({
    kwh: '',
    region: user?.electricity_region || 'IN',
    state: '',
    date: todayISO(),
    note: '',
  });

  useEffect(() => {
    if (user?.electricity_region) {
      setElecForm((prev) => ({ ...prev, region: user.electricity_region }));
    }
  }, [user?.electricity_region]);

  const loadData = async () => {
    setLoading(true);
    try {
      const [factorRes, entriesRes] = await Promise.all([
        api.getFactors(),
        api.listEmissions(),
      ]);
      setFactors(factorRes.factors);
      setRecentEntries((entriesRes.entries || []).slice(0, 8));
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Could not load emission factors.' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Build payload matching current active tab
  const currentPayload = useMemo(() => {
    if (activeTab === 'transport') {
      return {
        category: 'transport',
        mode: transportForm.mode,
        distance: transportForm.distance,
        distance_unit: transportForm.distance_unit,
        passengers: Number(transportForm.passengers || 1),
        date: transportForm.date,
        note: transportForm.note,
        departure_airport: transportForm.departure_airport,
        destination_airport: transportForm.destination_airport,
        cabin_class: transportForm.cabin_class,
      };
    }
    if (activeTab === 'food') {
      return {
        category: 'food',
        food_type: foodForm.food_type,
        quantity: foodForm.quantity,
        unit: foodForm.unit,
        date: foodForm.date,
        note: foodForm.note,
      };
    }
    return {
      category: 'electricity',
      kwh: elecForm.kwh,
      region: elecForm.region,
      state: elecForm.state,
      date: elecForm.date,
      note: elecForm.note,
    };
  }, [activeTab, transportForm, foodForm, elecForm]);

  const handlePreview = async () => {
    setPreviewError('');
    setPreview(null);
    try {
      const res = await api.calculatePreview(currentPayload);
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
      const res = await api.createEmission(currentPayload);
      setPreview(res.entry);
      setFeedback({
        type: 'success',
        message: `Logged ${res.entry.label}: ${formatKg(res.entry.emissions_kg)} kg CO₂e added to your tracker.`,
      });

      // Reset numeric input only so rapid logging stays convenient
      if (activeTab === 'transport') {
        setTransportForm((p) => ({ ...p, distance: '', note: '', departure_airport: '', destination_airport: '' }));
      } else if (activeTab === 'food') {
        setFoodForm((p) => ({ ...p, quantity: '', note: '' }));
      } else {
        setElecForm((p) => ({ ...p, kwh: '', note: '' }));
      }

      const listRes = await api.listEmissions();
      setRecentEntries((listRes.entries || []).slice(0, 8));
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Could not save activity.' });
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteEmission(id);
      setRecentEntries((prev) => prev.filter((item) => item.id !== id));
      setFeedback({ type: 'info', message: 'Activity removed.' });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message });
    }
  };

  // Selected factor metadata for transparency panel
  const selectedFactorMeta = useMemo(() => {
    if (!factors) return null;
    if (activeTab === 'transport') return factors.transport?.[transportForm.mode];
    if (activeTab === 'food') return factors.food?.[foodForm.food_type];
    return factors.electricity?.[elecForm.region];
  }, [factors, activeTab, transportForm.mode, foodForm.food_type, elecForm.region]);

  const isFlight = activeTab === 'transport' && transportForm.mode.startsWith('flight_');

  if (loading) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-16">
        <LoadingSpinner label="Loading calculation engine..." />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
          Track Carbon Activities
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Select a category, enter your activity details, preview the calculation, and save it.
        </p>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2">
        {TABS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => {
              setActiveTab(id);
              setPreview(null);
              setPreviewError('');
              setFeedback(null);
            }}
            className={`inline-flex items-center gap-2 rounded-xl border px-4 py-2.5 text-sm font-semibold transition ${
              activeTab === id
                ? 'border-eco-600 bg-eco-600 text-white shadow-sm'
                : 'border-emerald-100 bg-white text-slate-700 hover:bg-eco-50'
            }`}
          >
            <Icon className="h-4 w-4" />
            {label}
          </button>
        ))}
      </div>

      {feedback && (
        <Toast
          type={feedback.type}
          message={feedback.message}
          onClose={() => setFeedback(null)}
        />
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Form card */}
        <form onSubmit={handleSubmit} className="eco-card space-y-5 p-6 lg:col-span-2">
          {activeTab === 'transport' && (
            <>
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label htmlFor="t-mode" className="eco-label">
                    Transportation Mode
                  </label>
                  <select
                    id="t-mode"
                    value={transportForm.mode}
                    onChange={(e) => setTransportForm({ ...transportForm, mode: e.target.value })}
                    className="eco-input"
                  >
                    {Object.entries(factors?.transport || {}).map(([key, meta]) => (
                      <option key={key} value={key}>
                        {meta.label} ({meta.factor} kg CO₂e/{meta.unit})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="t-dist" className="eco-label">
                    Distance
                  </label>
                  <input
                    id="t-dist"
                    type="number"
                    min="0.1"
                    max="50000"
                    step="0.1"
                    required
                    value={transportForm.distance}
                    onChange={(e) => setTransportForm({ ...transportForm, distance: e.target.value })}
                    placeholder="e.g. 15"
                    className="eco-input"
                  />
                </div>

                <div>
                  <label htmlFor="t-unit" className="eco-label">
                    Unit
                  </label>
                  <select
                    id="t-unit"
                    value={transportForm.distance_unit}
                    onChange={(e) =>
                      setTransportForm({ ...transportForm, distance_unit: e.target.value })
                    }
                    className="eco-input"
                  >
                    <option value="km">Kilometers (km)</option>
                    <option value="mi">Miles (mi)</option>
                  </select>
                </div>

                <div>
                  <label htmlFor="t-pax" className="eco-label">
                    {transportForm.mode.startsWith('car_') || transportForm.mode === 'motorcycle'
                      ? 'Passengers (splits vehicle emissions)'
                      : 'Passengers'}
                  </label>
                  <input
                    id="t-pax"
                    type="number"
                    min="1"
                    max="50"
                    required
                    value={transportForm.passengers}
                    onChange={(e) =>
                      setTransportForm({ ...transportForm, passengers: e.target.value })
                    }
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
                    value={transportForm.date}
                    onChange={(e) => setTransportForm({ ...transportForm, date: e.target.value })}
                    className="eco-input"
                  />
                </div>
              </div>

              {isFlight && (
                <div className="rounded-xl border border-emerald-100 bg-eco-50/60 p-4">
                  <p className="mb-3 text-xs font-semibold text-eco-800">
                    Optional: Enter IATA airport codes (used if Carbon Interface API is configured)
                  </p>
                  <div className="grid gap-3 sm:grid-cols-3">
                    <input
                      type="text"
                      maxLength={3}
                      placeholder="From (e.g. DEL)"
                      value={transportForm.departure_airport}
                      onChange={(e) =>
                        setTransportForm({
                          ...transportForm,
                          departure_airport: e.target.value.toUpperCase(),
                        })
                      }
                      className="eco-input uppercase"
                    />
                    <input
                      type="text"
                      maxLength={3}
                      placeholder="To (e.g. BOM)"
                      value={transportForm.destination_airport}
                      onChange={(e) =>
                        setTransportForm({
                          ...transportForm,
                          destination_airport: e.target.value.toUpperCase(),
                        })
                      }
                      className="eco-input uppercase"
                    />
                    <select
                      value={transportForm.cabin_class}
                      onChange={(e) =>
                        setTransportForm({ ...transportForm, cabin_class: e.target.value })
                      }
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

              <div>
                <label htmlFor="t-note" className="eco-label">
                  Note (optional)
                </label>
                <input
                  id="t-note"
                  type="text"
                  maxLength={240}
                  value={transportForm.note}
                  onChange={(e) => setTransportForm({ ...transportForm, note: e.target.value })}
                  placeholder="e.g. Daily commute to college"
                  className="eco-input"
                />
              </div>
            </>
          )}

          {activeTab === 'food' && (
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label htmlFor="f-type" className="eco-label">
                  Food Item
                </label>
                <select
                  id="f-type"
                  value={foodForm.food_type}
                  onChange={(e) => setFoodForm({ ...foodForm, food_type: e.target.value })}
                  className="eco-input"
                >
                  {Object.entries(factors?.food || {}).map(([key, meta]) => (
                    <option key={key} value={key}>
                      {meta.label} — {meta.factor} kg CO₂e/kg ({meta.group})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="f-qty" className="eco-label">
                  Weight Consumed
                </label>
                <input
                  id="f-qty"
                  type="number"
                  min="1"
                  max={foodForm.unit === 'g' ? 50000 : 50}
                  step="any"
                  required
                  value={foodForm.quantity}
                  onChange={(e) => setFoodForm({ ...foodForm, quantity: e.target.value })}
                  placeholder={foodForm.unit === 'g' ? 'e.g. 250' : 'e.g. 0.5'}
                  className="eco-input"
                />
              </div>

              <div>
                <label htmlFor="f-unit" className="eco-label">
                  Unit
                </label>
                <select
                  id="f-unit"
                  value={foodForm.unit}
                  onChange={(e) => setFoodForm({ ...foodForm, unit: e.target.value })}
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
                  value={foodForm.date}
                  onChange={(e) => setFoodForm({ ...foodForm, date: e.target.value })}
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
                  value={foodForm.note}
                  onChange={(e) => setFoodForm({ ...foodForm, note: e.target.value })}
                  placeholder="e.g. Lunch bowl"
                  className="eco-input"
                />
              </div>
            </div>
          )}

          {activeTab === 'electricity' && (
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
                  value={elecForm.kwh}
                  onChange={(e) => setElecForm({ ...elecForm, kwh: e.target.value })}
                  placeholder="e.g. 12.5"
                  className="eco-input"
                />
              </div>

              <div>
                <label htmlFor="e-region" className="eco-label">
                  Electricity Grid Region
                </label>
                <select
                  id="e-region"
                  value={elecForm.region}
                  onChange={(e) => setElecForm({ ...elecForm, region: e.target.value })}
                  className="eco-input"
                >
                  {Object.entries(factors?.electricity || {}).map(([key, meta]) => (
                    <option key={key} value={key}>
                      {meta.label} ({meta.factor} {meta.metric})
                    </option>
                  ))}
                </select>
              </div>

              {elecForm.region === 'US' && (
                <div>
                  <label htmlFor="e-state" className="eco-label">
                    US State Code (optional, for Carbon Interface)
                  </label>
                  <input
                    id="e-state"
                    type="text"
                    maxLength={2}
                    placeholder="e.g. CA, NY, TX"
                    value={elecForm.state}
                    onChange={(e) =>
                      setElecForm({ ...elecForm, state: e.target.value.toUpperCase() })
                    }
                    className="eco-input uppercase"
                  />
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
                  value={elecForm.date}
                  onChange={(e) => setElecForm({ ...elecForm, date: e.target.value })}
                  className="eco-input"
                />
              </div>

              <div className="sm:col-span-2">
                <label htmlFor="e-note" className="eco-label">
                  Note (optional)
                </label>
                <input
                  id="e-note"
                  type="text"
                  maxLength={240}
                  value={elecForm.note}
                  onChange={(e) => setElecForm({ ...elecForm, note: e.target.value })}
                  placeholder="e.g. Daily meter reading or monthly bill share"
                  className="eco-input"
                />
              </div>
            </div>
          )}

          {previewError && <Toast type="error" message={previewError} />}

          <div className="flex flex-wrap gap-3 pt-2">
            <button type="button" onClick={handlePreview} className="eco-btn-secondary">
              <Calculator className="h-4 w-4" />
              Preview Calculation
            </button>
            <button type="submit" disabled={submitting} className="eco-btn-primary">
              <CheckCircle2 className="h-4 w-4" />
              {submitting ? 'Saving...' : 'Save Activity'}
            </button>
          </div>
        </form>

        {/* Live preview & documented factor card */}
        <div className="space-y-5">
          <div className="eco-card p-6">
            <h2 className="text-sm font-bold uppercase tracking-wider text-slate-500">
              Calculated Estimate
            </h2>
            {preview ? (
              <div className="mt-3">
                <p className="text-4xl font-extrabold text-eco-700">
                  {formatKg(preview.emissions_kg)}{' '}
                  <span className="text-base font-semibold text-slate-500">kg CO₂e</span>
                </p>
                <p className="mt-2 text-xs font-semibold text-slate-700">{preview.label}</p>
                <p className="mt-1 text-xs text-slate-500">
                  Method:{' '}
                  <span className="font-medium text-slate-700">
                    {preview.calculation_method === 'carbon_interface_api'
                      ? 'Carbon Interface API v1'
                      : 'Documented Local Factor'}
                  </span>
                </p>
                {preview.notes && <p className="mt-2 text-xs text-slate-500">{preview.notes}</p>}
              </div>
            ) : (
              <p className="mt-3 text-sm text-slate-400">
                Enter your values and click <strong>Preview Calculation</strong> or{' '}
                <strong>Save Activity</strong> to calculate exact emissions.
              </p>
            )}
          </div>

          {selectedFactorMeta && (
            <div className="rounded-2xl border border-emerald-100 bg-eco-50/70 p-5">
              <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-eco-800">
                <Info className="h-4 w-4" />
                Documented Emission Factor
              </div>
              <p className="mt-2 text-lg font-extrabold text-slate-900">
                {selectedFactorMeta.factor}{' '}
                <span className="text-xs font-semibold text-slate-600">
                  {selectedFactorMeta.metric || `kg CO₂e / ${selectedFactorMeta.unit}`}
                </span>
              </p>
              <p className="mt-2 text-xs leading-relaxed text-slate-600">
                <strong>Source:</strong> {selectedFactorMeta.source}
              </p>
              {selectedFactorMeta.notes && (
                <p className="mt-1.5 text-xs text-slate-500">{selectedFactorMeta.notes}</p>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Recently logged quick table */}
      {recentEntries.length > 0 && (
        <div className="eco-card p-6">
          <h2 className="mb-4 text-base font-bold text-slate-900">Recently Logged</h2>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[560px] text-left text-sm">
              <thead>
                <tr className="border-b border-slate-100 text-xs font-semibold uppercase tracking-wider text-slate-400">
                  <th className="pb-2.5 pr-4">Date</th>
                  <th className="pb-2.5 pr-4">Activity</th>
                  <th className="pb-2.5 pr-4">Amount</th>
                  <th className="pb-2.5 pr-4">Emissions</th>
                  <th className="pb-2.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {recentEntries.map((entry) => (
                  <tr key={entry.id}>
                    <td className="py-2.5 pr-4 text-xs text-slate-600">
                      {formatDateShort(entry.date)}
                    </td>
                    <td className="py-2.5 pr-4">
                      <span className="font-medium text-slate-800">{entry.label}</span>
                      {entry.user_note && (
                        <span className="block text-xs text-slate-400">{entry.user_note}</span>
                      )}
                    </td>
                    <td className="py-2.5 pr-4 text-slate-600">
                      {entry.quantity} {entry.unit}
                    </td>
                    <td className="py-2.5 pr-4 font-bold text-eco-700">
                      {formatKg(entry.emissions_kg)} kg
                    </td>
                    <td className="py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleDelete(entry.id)}
                        className="rounded-lg p-1.5 text-slate-400 transition hover:bg-red-50 hover:text-red-600"
                        aria-label={`Delete ${entry.label}`}
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
