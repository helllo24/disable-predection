import React from 'react';
import { Cpu, Database, ShieldCheck, Layers, Award } from 'lucide-react';

/**
 * ModelInfoCard Component
 * Displays honest metadata for the genuine PIMA Diabetes prediction model.
 */
const ModelInfoCard = ({
  metadata = {},
  modelName,
  model,
  modelVersion,
  threshold,
  probability,
}) => {
  const displayAlgorithm =
    modelName ||
    model ||
    metadata.algorithm ||
    metadata.model_type ||
    'PIMA Logistic Regression (Balanced + Sigmoid Calibrated)';

  const displayDataset =
    metadata.dataset_name || 'Pima Indians Diabetes (UCI/NIDDK, N=768)';

  const displayVersion =
    modelVersion || metadata.model_version || 'pima-2.0.0';

  const featureCount = metadata.features ? metadata.features.length : 8;

  const displayAuc =
    metadata.metrics?.roc_auc !== undefined
      ? Number(metadata.metrics.roc_auc).toFixed(4)
      : '0.8131';

  const displayStatus =
    metadata.external_validation_status ||
    'Internal Holdout (N=154); External Pending';

  return (
    <div className="bg-slate-900 text-white rounded-xl p-5 shadow-lg border border-slate-800">
      <div className="flex items-center justify-between pb-4 border-b border-slate-800 mb-4">
        <div className="flex items-center gap-2.5">
          <div className="p-2 bg-blue-600/20 text-blue-400 rounded-lg">
            <Cpu className="w-5 h-5" />
          </div>
          <div>
            <h4 className="font-bold text-sm tracking-wide text-white">Behind the Prediction</h4>
            <p className="text-xs text-slate-400">Genuine Clinical Cohort ML Model Metadata</p>
          </div>
        </div>
        <span className="badge-pill bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 text-xs">
          ● Active PIMA Model
        </span>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-xs">
        <div>
          <span className="text-slate-400 block mb-1">Algorithm</span>
          <span className="font-semibold text-slate-200 flex items-center gap-1 text-sm">
            <Layers className="w-3.5 h-3.5 text-blue-400 shrink-0" />
            {displayAlgorithm}
          </span>
        </div>

        <div>
          <span className="text-slate-400 block mb-1">Training Dataset</span>
          <span className="font-semibold text-slate-200 flex items-center gap-1 text-sm">
            <Database className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
            {displayDataset}
          </span>
        </div>

        <div>
          <span className="text-slate-400 block mb-1">Model Version</span>
          <span className="font-semibold text-slate-200 flex items-center gap-1 text-sm">
            <Award className="w-3.5 h-3.5 text-amber-400 shrink-0" />
            {displayVersion}
          </span>
        </div>

        <div>
          <span className="text-slate-400 block mb-1">Predictor Features</span>
          <span className="font-semibold text-slate-200 text-sm">
            {featureCount} PIMA Clinical Features
          </span>
        </div>

        <div>
          <span className="text-slate-400 block mb-1">Holdout Test ROC-AUC</span>
          <span className="font-semibold text-emerald-400 text-sm">
            {displayAuc}
          </span>
        </div>

        <div>
          <span className="text-slate-400 block mb-1">Validation Scope</span>
          <span className="font-semibold text-cyan-400 flex items-center gap-1 text-xs">
            <ShieldCheck className="w-3.5 h-3.5 shrink-0" />
            {displayStatus}
          </span>
        </div>
      </div>

      {(threshold !== undefined || probability !== undefined) && (
        <div className="mt-4 pt-3 border-t border-slate-800 flex flex-wrap gap-4 text-xs text-slate-400">
          {threshold !== undefined && (
            <span>Decision Threshold: <strong className="text-slate-200">{Number(threshold).toFixed(2)}</strong></span>
          )}
          {probability !== undefined && Number.isFinite(Number(probability)) && (
            <span>Calibrated Probability: <strong className="text-slate-200">{(Number(probability) * 100).toFixed(1)}%</strong></span>
          )}
        </div>
      )}
    </div>
  );
};

export default ModelInfoCard;
