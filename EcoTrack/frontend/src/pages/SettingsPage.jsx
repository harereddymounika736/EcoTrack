import React, { useEffect, useState } from 'react';
import { Save, Database, ShieldCheck, Cpu, Globe2 } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import Toast from '../components/Toast';

export default function SettingsPage() {
  const { user, setUser } = useAuth();
  const [form, setForm] = useState({
    name: user?.name || '',
    budget_period: user?.budget_period || 'monthly',
    monthly_budget_kg: String(user?.monthly_budget_kg ?? 250),
    daily_budget_kg: String(
      user?.daily_budget_kg ?? ((user?.monthly_budget_kg ?? 250) / 30).toFixed(1)
    ),
    electricity_region: user?.electricity_region || 'IN',
  });
  const [health, setHealth] = useState(null);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState(null);

  useEffect(() => {
    api.health().then(setHealth).catch(() => {});
  }, []);

  useEffect(() => {
    if (user) {
      setForm({
        name: user.name || '',
        budget_period: user.budget_period || 'monthly',
        monthly_budget_kg: String(user.monthly_budget_kg ?? 250),
        daily_budget_kg: String(
          user.daily_budget_kg ?? ((user.monthly_budget_kg ?? 250) / 30).toFixed(1)
        ),
        electricity_region: user.electricity_region || 'IN',
      });
    }
  }, [user]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFeedback(null);

    const budgetNum = Number(form.monthly_budget_kg);
    const dailyNum = Number(form.daily_budget_kg);
    if (!Number.isFinite(budgetNum) || budgetNum <= 0) {
      setFeedback({ type: 'error', message: 'Monthly budget must be a positive number.' });
      return;
    }
    if (!Number.isFinite(dailyNum) || dailyNum <= 0) {
      setFeedback({ type: 'error', message: 'Daily budget must be a positive number.' });
      return;
    }

    setSaving(true);
    try {
      const res = await api.updateMe({
        name: form.name.trim(),
        budget_period: form.budget_period,
        monthly_budget_kg: budgetNum,
        daily_budget_kg: dailyNum,
        electricity_region: form.electricity_region,
      });
      setUser(res.user);
      setFeedback({ type: 'success', message: 'Your preferences have been updated.' });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Could not save settings.' });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-4xl space-y-6">
      <p className="text-sm text-slate-600">
        Customize your monthly carbon budget, default electricity grid region, and inspect backend status.
      </p>

      {feedback && (
        <Toast
          type={feedback.type}
          message={feedback.message}
          onClose={() => setFeedback(null)}
        />
      )}

      <form onSubmit={handleSubmit} className="eco-card space-y-5 p-6">
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label htmlFor="s-name" className="eco-label">
              Full Name
            </label>
            <input
              id="s-name"
              type="text"
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="eco-input"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="eco-label">Email Address</label>
            <input
              type="email"
              value={user?.email || ''}
              disabled
              className="eco-input cursor-not-allowed bg-slate-50 text-slate-500"
            />
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="s-period" className="eco-label">
              Active Carbon Budget Period
            </label>
            <select
              id="s-period"
              value={form.budget_period}
              onChange={(e) => setForm({ ...form, budget_period: e.target.value })}
              className="eco-input"
            >
              <option value="monthly">Monthly Carbon Budget</option>
              <option value="daily">Daily Carbon Budget</option>
            </select>
            <p className="mt-1 text-xs text-slate-400">
              Choose whether your dashboard highlights a daily or monthly limit.
            </p>
          </div>

          <div>
            <label htmlFor="s-budget" className="eco-label">
              Monthly Carbon Budget (kg CO₂e)
            </label>
            <input
              id="s-budget"
              type="number"
              min="1"
              max="50000"
              step="1"
              required
              value={form.monthly_budget_kg}
              onChange={(e) => setForm({ ...form, monthly_budget_kg: e.target.value })}
              className="eco-input"
            />
            <p className="mt-1 text-xs text-slate-400">
              Used for your monthly progress bar and Eco Warrior badge.
            </p>
          </div>

          <div>
            <label htmlFor="s-daily-budget" className="eco-label">
              Daily Carbon Budget (kg CO₂e)
            </label>
            <input
              id="s-daily-budget"
              type="number"
              min="0.5"
              max="5000"
              step="0.5"
              required
              value={form.daily_budget_kg}
              onChange={(e) => setForm({ ...form, daily_budget_kg: e.target.value })}
              className="eco-input"
            />
            <p className="mt-1 text-xs text-slate-400">
              Used when Daily Carbon Budget mode is active.
            </p>
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="s-region" className="eco-label">
              Default Electricity Grid Region
            </label>
            <select
              id="s-region"
              value={form.electricity_region}
              onChange={(e) => setForm({ ...form, electricity_region: e.target.value })}
              className="eco-input"
            >
              <option value="IN">India — CEA Grid (0.727 kg CO₂/kWh)</option>
              <option value="US">United States — EPA Benchmark (0.350 kg CO₂/kWh)</option>
              <option value="GB">United Kingdom — DESNZ (0.20705 kg CO₂e/kWh)</option>
            </select>
          </div>
        </div>

        <button type="submit" disabled={saving} className="eco-btn-primary">
          <Save className="h-4 w-4" />
          {saving ? 'Saving...' : 'Save Preferences'}
        </button>
      </form>

      {/* Live backend integration status */}
      {health && (
        <div className="eco-card p-6">
          <h2 className="text-base font-bold text-slate-900">Backend Integration Status</h2>
          <p className="mb-4 text-xs text-slate-500">
            Safe status indicators only — secret API keys are never sent to the browser.
          </p>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <div className="flex items-center gap-2 text-xs font-bold text-slate-700">
                <ShieldCheck className="h-4 w-4 text-eco-600" />
                Authentication
              </div>
              <p className="mt-1.5 text-sm font-bold text-slate-900">
                {health.database?.auth_mode === 'firebase_auth'
                  ? 'Firebase Auth'
                  : 'Local JWT Fallback'}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {health.database?.auth_mode === 'firebase_auth'
                  ? 'ID tokens verified via Admin SDK'
                  : 'Set Firebase credentials to enable'}
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <div className="flex items-center gap-2 text-xs font-bold text-slate-700">
                <Database className="h-4 w-4 text-eco-600" />
                Database
              </div>
              <p className="mt-1.5 text-sm font-bold text-slate-900">
                {health.database?.mode === 'firestore'
                  ? 'Firebase Firestore'
                  : 'Local JSON Fallback'}
              </p>
              <p className="mt-1 text-xs text-slate-500">{health.database?.detail}</p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <div className="flex items-center gap-2 text-xs font-bold text-slate-700">
                <Cpu className="h-4 w-4 text-eco-600" />
                Groq AI API
              </div>
              <p className="mt-1.5 text-sm font-bold text-slate-900">
                {health.integrations?.groq_ai_configured ? 'Connected' : 'Fallback Active'}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {health.integrations?.groq_ai_configured
                  ? `Model: ${health.integrations.groq_model}`
                  : 'Set GROQ_API_KEY in backend/.env'}
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <div className="flex items-center gap-2 text-xs font-bold text-slate-700">
                <Globe2 className="h-4 w-4 text-eco-600" />
                Carbon Interface API
              </div>
              <p className="mt-1.5 text-sm font-bold text-slate-900">
                {health.integrations?.carbon_interface_configured
                  ? 'Connected'
                  : 'Local Factors Active'}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {health.integrations?.carbon_interface_configured
                  ? 'Live API enabled for supported trips/grids'
                  : 'Optional: set CARBON_INTERFACE_API_KEY'}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
