import React, { useState, useEffect } from 'react';
import { getResearchDashboardData } from '../services/api';
import {
  LineChart,
  AlertTriangle,
  CheckCircle2,
  RefreshCw,
} from 'lucide-react';

const ResearchValidation = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState('overview');

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await getResearchDashboardData();
      setData(res);
    } catch (err) {
      console.error('Failed to load research dashboard data:', err);
      setError('Failed to load experimental research data. Please ensure backend is running.');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] space-y-3 text-center">
        <div className="w-8 h-8 border-4 border-blue-600 border-t-transparent rounded-full animate-spin" />
        <p className="text-xs text-slate-500 font-medium">Loading genuine PIMA research results and metrics...</p>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="p-6 bg-red-50 border border-red-200 rounded-2xl text-red-700 text-sm">
        {error || 'Research evaluation data is unavailable.'}
      </div>
    );
  }

  const ds = data.dataset || {};
  const classDist = ds.class_distribution || {};
  const splitDist = ds.split_distribution || {};
  const trainSplit = splitDist.train || {};
  const testSplit = splitDist.test || {};
  const comparison = Array.isArray(data.model_comparison) ? data.model_comparison : [];
  const selected = data.selected_model || {};
  const holdout = data.holdout_test || {};
  const cm = holdout.confusion_matrix || {};
  const subgroups = Array.isArray(data.subgroup_analysis) ? data.subgroup_analysis : [];
  const featureImp = Array.isArray(data.feature_importance) ? data.feature_importance : [];
  const extVal = data.external_validation || {};
  const limitations = Array.isArray(data.limitations) ? data.limitations : [];

  return (
    <div className="space-y-8 pb-16">
      {/* HEADER */}
      <div className="bg-slate-900 text-white p-6 sm:p-8 rounded-2xl border border-slate-800 shadow-xl flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-teal-500/10 border border-teal-400/30 text-teal-300 text-xs font-bold uppercase tracking-wider mb-2">
            <LineChart className="w-3.5 h-3.5 text-teal-400" />
            <span>ACADEMIC AI/ML RESEARCH DASHBOARD</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
            Research & Model Performance
          </h1>
          <p className="text-slate-300 text-xs sm:text-sm mt-1 max-w-2xl">
            Empirical evaluation strictly on the genuine UCI/NIDDK Pima Indians Diabetes dataset ({ds.total_record_count ?? 768} records), with zero synthetic data.
          </p>
        </div>

        <button
          onClick={fetchDashboardData}
          className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-xl border border-slate-700 flex items-center gap-1.5 transition-colors"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Reload Metrics</span>
        </button>
      </div>

      {/* TAB NAVIGATION */}
      <div className="flex border-b border-slate-200 overflow-x-auto gap-2 text-xs font-bold text-slate-600">
        {[
          { id: 'overview', label: 'Dataset & Split' },
          { id: 'comparison', label: 'Training CV Comparison' },
          { id: 'performance', label: 'Holdout Test & Baseline' },
          { id: 'fairness', label: 'Age Subgroups & Features' },
          { id: 'external', label: 'External Validation' },
          { id: 'limitations', label: 'Cohort Limitations' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`pb-3 px-3 transition-colors border-b-2 whitespace-nowrap ${
              activeTab === tab.id
                ? 'border-blue-600 text-blue-600 font-extrabold'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB 1: DATASET & ARCHITECTURE OVERVIEW */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div className="health-card p-4">
              <span className="text-slate-400 text-[10px] font-bold uppercase block mb-1">Total Cohort (N)</span>
              <span className="text-2xl font-extrabold text-slate-900">{ds.total_record_count ?? 768}</span>
              <span className="text-[10px] text-slate-500 block">Genuine PIMA Clinical Records</span>
            </div>

            <div className="health-card p-4">
              <span className="text-slate-400 text-[10px] font-bold uppercase block mb-1">Diabetic Cases</span>
              <span className="text-2xl font-extrabold text-red-600">{classDist.positive_count ?? 268}</span>
              <span className="text-[10px] text-slate-500 block">{classDist.positive_pct ?? 34.9}% Positive Prevalence</span>
            </div>

            <div className="health-card p-4">
              <span className="text-slate-400 text-[10px] font-bold uppercase block mb-1">Non-Diabetic Cases</span>
              <span className="text-2xl font-extrabold text-emerald-600">{classDist.negative_count ?? 500}</span>
              <span className="text-[10px] text-slate-500 block">{classDist.negative_pct ?? 65.1}% Majority Class</span>
            </div>

            <div className="health-card p-4">
              <span className="text-slate-400 text-[10px] font-bold uppercase block mb-1">Holdout Test Set</span>
              <span className="text-2xl font-extrabold text-blue-600">{ds.test_count ?? 154}</span>
              <span className="text-[10px] text-slate-500 block">20.0% Stratified Split</span>
            </div>
          </div>

          <div className="health-card p-6 space-y-3">
            <h3 className="font-bold text-sm text-slate-900">Stratified Dataset Partitioning (Zero Data Leakage)</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 text-slate-700 font-bold border-b border-slate-200">
                  <tr>
                    <th className="p-3">Partition</th>
                    <th className="p-3">Samples (n)</th>
                    <th className="p-3">Share (%)</th>
                    <th className="p-3">Non-Diabetic (n)</th>
                    <th className="p-3">Diabetic (n)</th>
                    <th className="p-3">Prevalence (%)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  <tr>
                    <td className="p-3 font-semibold text-slate-800">Training Split (with 5-fold CV)</td>
                    <td className="p-3 font-mono">{trainSplit.total ?? 614}</td>
                    <td className="p-3">80.0%</td>
                    <td className="p-3 font-mono">{trainSplit.negative ?? 400}</td>
                    <td className="p-3 font-mono">{trainSplit.positive ?? 214}</td>
                    <td className="p-3">{trainSplit.total ? ((trainSplit.positive / trainSplit.total) * 100).toFixed(2) : '34.85'}%</td>
                  </tr>
                  <tr>
                    <td className="p-3 font-semibold text-slate-800">Untouched Holdout Test Split</td>
                    <td className="p-3 font-mono">{testSplit.total ?? 154}</td>
                    <td className="p-3">20.0%</td>
                    <td className="p-3 font-mono">{testSplit.negative ?? 100}</td>
                    <td className="p-3 font-mono">{testSplit.positive ?? 54}</td>
                    <td className="p-3">{testSplit.total ? ((testSplit.positive / testSplit.total) * 100).toFixed(2) : '35.06'}%</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: MODEL COMPARISON */}
      {activeTab === 'comparison' && (
        <div className="space-y-6">
          <div className="health-card p-6 space-y-4">
            <div>
              <h3 className="font-bold text-sm text-slate-900">
                5x3 Repeated Stratified Cross-Validation (Training Split Only, N={ds.train_count ?? 614})
              </h3>
              <p className="text-xs text-slate-500 mt-1">
                All candidate models use class imbalance weighting and fold-isolated median imputation/scaling.
              </p>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 text-slate-700 font-bold border-b border-slate-200">
                  <tr>
                    <th className="p-3">Algorithm</th>
                    <th className="p-3">CV ROC-AUC</th>
                    <th className="p-3">CV Accuracy</th>
                    <th className="p-3">CV Precision</th>
                    <th className="p-3">CV Recall</th>
                    <th className="p-3">CV F1-Score</th>
                    <th className="p-3">CV Brier</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {comparison.map((row) => {
                    const isBest = row.algorithm === selected.algorithm;
                    return (
                      <tr key={row.algorithm} className={isBest ? 'bg-blue-50/60 font-bold' : 'hover:bg-slate-50'}>
                        <td className="p-3 text-slate-800 flex items-center gap-1.5">
                          {isBest && <CheckCircle2 className="w-3.5 h-3.5 text-blue-600 shrink-0" />}
                          <span>{row.algorithm}{isBest ? ' (Selected)' : ''}</span>
                        </td>
                        <td className="p-3 font-mono text-blue-700">
                          {Number(row.cv_roc_auc_mean).toFixed(4)} ± {Number(row.cv_roc_auc_std).toFixed(4)}
                        </td>
                        <td className="p-3 font-mono">{Number(row.cv_accuracy_mean).toFixed(4)}</td>
                        <td className="p-3 font-mono">{Number(row.cv_precision_mean).toFixed(4)}</td>
                        <td className="p-3 font-mono">{Number(row.cv_recall_mean).toFixed(4)}</td>
                        <td className="p-3 font-mono">{Number(row.cv_f1_mean).toFixed(4)}</td>
                        <td className="p-3 font-mono">{Number(row.cv_brier_mean).toFixed(4)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: HOLDOUT PERFORMANCE & BASELINE */}
      {activeTab === 'performance' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div className="health-card p-5 space-y-1">
              <span className="text-slate-400 text-xs font-bold uppercase block">Test Accuracy vs Baseline</span>
              <span className="text-3xl font-extrabold text-slate-900">
                {((holdout.accuracy ?? 0) * 100).toFixed(2)}%
              </span>
              <span className="text-xs text-slate-500 block font-mono">
                Majority Baseline: {((holdout.majority_baseline_accuracy ?? 0) * 100).toFixed(2)}% (+{((holdout.accuracy_lift_over_baseline ?? 0) * 100).toFixed(2)}%)
              </span>
            </div>

            <div className="health-card p-5 space-y-1">
              <span className="text-slate-400 text-xs font-bold uppercase block">ROC-AUC (Holdout N={holdout.test_records ?? 154})</span>
              <span className="text-3xl font-extrabold text-emerald-600">{Number(holdout.roc_auc ?? 0).toFixed(4)}</span>
              <span className="text-xs text-slate-500 block font-mono">PR-AUC: {Number(holdout.pr_auc ?? 0).toFixed(4)}</span>
            </div>

            <div className="health-card p-5 space-y-1">
              <span className="text-slate-400 text-xs font-bold uppercase block">F1-Score (Threshold {selected.decision_threshold ?? 0.40})</span>
              <span className="text-3xl font-extrabold text-blue-600">{Number(holdout.f1_score ?? 0).toFixed(4)}</span>
              <span className="text-xs text-slate-500 block font-mono">Brier Score: {Number(holdout.brier_score ?? 0).toFixed(4)}</span>
            </div>

            <div className="health-card p-5 space-y-1">
              <span className="text-slate-400 text-xs font-bold uppercase block">Precision (PPV)</span>
              <span className="text-3xl font-extrabold text-teal-600">{Number(holdout.precision_ppv ?? 0).toFixed(4)}</span>
              <span className="text-xs text-slate-500 block font-mono">NPV: {Number(holdout.npv ?? 0).toFixed(4)}</span>
            </div>

            <div className="health-card p-5 space-y-1">
              <span className="text-slate-400 text-xs font-bold uppercase block">Sensitivity / Recall</span>
              <span className="text-3xl font-extrabold text-indigo-600">{Number(holdout.sensitivity_recall ?? 0).toFixed(4)}</span>
              <span className="text-xs text-slate-500 block font-mono">True Positives: {cm.tp ?? 0} / {(cm.tp ?? 0) + (cm.fn ?? 0)}</span>
            </div>

            <div className="health-card p-5 space-y-1">
              <span className="text-slate-400 text-xs font-bold uppercase block">Specificity</span>
              <span className="text-3xl font-extrabold text-cyan-600">{Number(holdout.specificity ?? 0).toFixed(4)}</span>
              <span className="text-xs text-slate-500 block font-mono">True Negatives: {cm.tn ?? 0} / {(cm.tn ?? 0) + (cm.fp ?? 0)}</span>
            </div>
          </div>

          <div className="health-card p-6 space-y-3">
            <h3 className="font-bold text-sm text-slate-900">Holdout Test Confusion Matrix (N={holdout.test_records ?? 154})</h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs font-mono">
              <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl">
                <span className="text-slate-500 block">True Negatives (TN)</span>
                <span className="text-xl font-extrabold text-emerald-700">{cm.tn ?? 0}</span>
              </div>
              <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl">
                <span className="text-slate-500 block">False Positives (FP)</span>
                <span className="text-xl font-extrabold text-amber-700">{cm.fp ?? 0}</span>
              </div>
              <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl">
                <span className="text-slate-500 block">False Negatives (FN)</span>
                <span className="text-xl font-extrabold text-rose-700">{cm.fn ?? 0}</span>
              </div>
              <div className="p-3 bg-blue-50 border border-blue-200 rounded-xl">
                <span className="text-slate-500 block">True Positives (TP)</span>
                <span className="text-xl font-extrabold text-blue-700">{cm.tp ?? 0}</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 4: SUBGROUP ANALYSIS & FEATURE IMPORTANCE */}
      {activeTab === 'fairness' && (
        <div className="space-y-6">
          <div className="health-card p-6 space-y-4">
            <h3 className="font-bold text-sm text-slate-900">Holdout Age Subgroup Breakdown (Pima Female Cohort)</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 text-slate-700 font-bold border-b border-slate-200">
                  <tr>
                    <th className="p-3">Age Subgroup</th>
                    <th className="p-3">Samples (n)</th>
                    <th className="p-3">Prevalence (%)</th>
                    <th className="p-3">Accuracy</th>
                    <th className="p-3">Sensitivity</th>
                    <th className="p-3">Specificity</th>
                    <th className="p-3">ROC-AUC</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-mono">
                  {subgroups.map((sg) => (
                    <tr key={sg.subgroup}>
                      <td className="p-3 font-sans font-semibold">{sg.subgroup}</td>
                      <td className="p-3">{sg.n_records}</td>
                      <td className="p-3">{sg.positive_prevalence_pct}%</td>
                      <td className="p-3">{Number(sg.accuracy).toFixed(4)}</td>
                      <td className="p-3">{Number(sg.sensitivity_recall).toFixed(4)}</td>
                      <td className="p-3">{Number(sg.specificity).toFixed(4)}</td>
                      <td className="p-3 text-blue-700 font-bold">{Number(sg.roc_auc).toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="health-card p-6 space-y-4">
            <h3 className="font-bold text-sm text-slate-900">Normalized Feature Importance (Selected Model)</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              {featureImp.map((item) => (
                <div key={item.feature} className="p-3 bg-slate-50 rounded-xl border border-slate-200 flex items-center justify-between">
                  <span className="font-semibold text-slate-800">{item.feature}</span>
                  <span className="font-mono font-bold text-blue-700">{(Number(item.importance) * 100).toFixed(1)}%</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 5: EXTERNAL VALIDATION */}
      {activeTab === 'external' && (
        <div className="space-y-6">
          <div className="health-card p-6 space-y-4">
            <h3 className="font-bold text-sm text-slate-900">External Validation Status</h3>
            <div className="bg-slate-50 p-4 rounded-xl border border-slate-200">
              <span className="badge-pill badge-blue mb-2">Internal Holdout Test Split</span>
              <h4 className="font-bold text-sm text-slate-900">Pima Indians Diabetes Holdout Set</h4>
              <p className="text-xs text-slate-600 mt-1 font-mono">
                N={holdout.test_records ?? 154} | Accuracy={((holdout.accuracy ?? 0) * 100).toFixed(2)}% | ROC-AUC={Number(holdout.roc_auc ?? 0).toFixed(4)} | Brier={Number(holdout.brier_score ?? 0).toFixed(4)}
              </p>
            </div>

            <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl text-xs text-amber-900">
              <p className="font-bold mb-1">Status: {extVal.status || 'PENDING_GENUINE_DATASET'}</p>
              <p>{extVal.audit_note}</p>
            </div>
          </div>
        </div>
      )}

      {/* TAB 6: LIMITATIONS */}
      {activeTab === 'limitations' && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
          {limitations.map((lim, idx) => (
            <div key={idx} className="health-card p-5 space-y-2">
              <h4 className="font-bold text-sm text-slate-900 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0" />
                Limitation {idx + 1}
              </h4>
              <p className="text-xs text-slate-600 leading-relaxed">{lim}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default ResearchValidation;
