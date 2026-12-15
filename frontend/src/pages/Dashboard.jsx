
import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import RiskGauge from '../components/RiskGauge';

import {
  getLatestBMI,
  getLatestDiabetesPrediction,
  downloadHealthReportPDF
} from '../services/api';

import {
  Activity,
  Sparkles,
  LineChart,
  Stethoscope,
  ArrowRight,
  Layers,
  Clock,
  Heart,
  FileDown
} from 'lucide-react';

const Dashboard = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [latestDiabetes, setLatestDiabetes] = useState(null);
  const [loadingDiabetes, setLoadingDiabetes] = useState(true);
  const [latestBMI, setLatestBMI] = useState(null);

  const [downloadingPDF, setDownloadingPDF] = useState(false);

  // Load Dashboard Data
  useEffect(() => {
    let isMounted = true;

    const loadDashboardData = async () => {
      try {
        const diab = await getLatestDiabetesPrediction();
        if (isMounted) setLatestDiabetes(diab);
      } catch (err) {
        console.error(
          "Failed to load latest diabetes prediction:",
          err
        );
      } finally {
        if (isMounted) setLoadingDiabetes(false);
      }

      try {
        const bmiData = await getLatestBMI();
        if (isMounted) setLatestBMI(bmiData);
      } catch (err) {
        console.error("Failed to load BMI data:", err);
      }
    };

    loadDashboardData();

    return () => {
      isMounted = false;
    };
  }, []);

  // Download Health Report PDF
  const handleDownloadPDF = async () => {
    try {
      setDownloadingPDF(true);

      const pdfBlob = await downloadHealthReportPDF();

      if (!pdfBlob || pdfBlob.size === 0) {
        throw new Error('The generated PDF is empty.');
      }

      const url = window.URL.createObjectURL(
        new Blob([pdfBlob], {
          type: 'application/pdf'
        })
      );

      const link = document.createElement('a');

      link.href = url;
      link.download = 'My_Health_Report.pdf';

      document.body.appendChild(link);
      link.click();

      document.body.removeChild(link);

      window.setTimeout(() => {
        window.URL.revokeObjectURL(url);
      }, 1000);

    } catch (error) {
      console.error('PDF Download Error:', error);

      alert(
        'Unable to download health report. Please try again.'
      );
    } finally {
      setDownloadingPDF(false);
    }
  };

  const prob = latestDiabetes?.probability ?? 0.0;

  const category =
    latestDiabetes?.risk_category ||
    latestDiabetes?.risk ||
    (latestDiabetes ? 'Low' : 'No Assessment Yet');

  const threshold = latestDiabetes?.threshold ?? 0.40;

  return (
    <div className="space-y-8 pb-12">

      {/* TOP GREETING BANNER */}
      <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 text-white p-6 sm:p-8 rounded-2xl border border-slate-800 shadow-xl relative overflow-hidden">

        <div className="absolute top-0 right-0 -mr-16 -mt-16 w-64 h-64 bg-blue-500/10 rounded-full blur-3xl pointer-events-none" />

        <div className="relative z-10 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">

          <div>
            <div className="flex items-center gap-2 mb-1">

              <span className="badge-pill bg-blue-500/20 text-blue-300 border border-blue-400/30 text-[10px]">
                AI COMMAND CENTER
              </span>

              <span className="text-xs text-slate-400">
                ● System Operational
              </span>

            </div>

            <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
              Good morning, {user?.full_name || 'Patient'}
            </h1>

            <p className="text-slate-300 text-xs sm:text-sm mt-1">
              Your Diabetes Risk Intelligence & Machine Learning Health Dashboard
            </p>
          </div>

          {/* DASHBOARD ACTION BUTTONS */}
          <div className="flex flex-wrap items-center gap-3">

            <button
              onClick={handleDownloadPDF}
              disabled={downloadingPDF}
              className="px-5 py-2.5 bg-white hover:bg-slate-100 text-slate-900 font-bold text-xs rounded-xl shadow-lg flex items-center gap-2 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <FileDown className="w-4 h-4 text-blue-600" />

              <span>
                {downloadingPDF
                  ? 'Generating PDF...'
                  : 'Download Health Report'}
              </span>
            </button>

            <button
              onClick={() => navigate('/diabetes-prediction')}
              className="px-5 py-2.5 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-xl shadow-lg shadow-blue-600/30 flex items-center gap-2 transition-all transform hover:-translate-y-0.5"
            >
              <Sparkles className="w-4 h-4 text-cyan-300" />

              <span>Run New Assessment</span>
            </button>

          </div>
        </div>
      </div>

      {/* EXPANDED DIABETES RISK SUMMARY */}
      <div className="grid grid-cols-1 grid-cols-12 gap-6">

        <div className="col-span-12 health-card p-6 sm:p-8 lg:p-10 flex flex-col justify-between space-y-6 relative overflow-hidden">

          <div className="flex items-center justify-between border-b border-slate-100 pb-4">

            <div className="flex items-center gap-3">

              <div className="p-3 bg-blue-50 text-blue-600 rounded-xl">
                <Activity className="w-6 h-6" />
              </div>

              <div>
                <h3 className="font-bold text-slate-900 text-base sm:text-lg">
                  Diabetes Risk Intelligence
                </h3>

                <p className="text-xs sm:text-sm text-slate-500">
                  Latest Calibrated ML Assessment
                </p>
              </div>

            </div>

            <span className="text-xs sm:text-sm text-slate-400 font-mono">
              {latestDiabetes?.created_at || latestDiabetes?.prediction_date
                ? new Date(
                    latestDiabetes.created_at || latestDiabetes.prediction_date
                  ).toLocaleDateString()
                : 'No Prediction Recorded'}
            </span>

          </div>

          {/* ENLARGED RISK GAUGE */}
          <div className="py-10 sm:py-12 min-h-[460px] flex items-center justify-center">

            <div className="transform scale-125 sm:scale-150 origin-center">
              <RiskGauge
                probability={prob}
                threshold={threshold}
                category={category}
              />
            </div>

          </div>

          {/* DECISION THRESHOLD */}
          <div className="bg-slate-50 p-4 sm:p-5 rounded-xl border border-slate-200/60 flex items-center justify-between text-xs sm:text-sm">

            <div className="flex items-center gap-2">
              <Clock className="w-4 h-4 text-slate-400" />

              <span className="text-slate-600">
                Decision Threshold:{' '}
                <strong>
                  {(threshold * 100).toFixed(1)}%
                </strong>
              </span>
            </div>

            <button
              onClick={() => navigate('/diabetes-prediction')}
              className="text-blue-600 font-bold hover:underline flex items-center gap-1"
            >
              View Assessment
              <ArrowRight className="w-4 h-4" />
            </button>

          </div>
        </div>
      </div>

      {/* QUICK NAVIGATION ACTION CARDS */}
      <div>

        <h3 className="text-base font-bold text-slate-900 mb-4 flex items-center gap-2">
          <Layers className="w-4 h-4 text-blue-600" />
          <span>
            AI Clinical Services & Research Navigation
          </span>
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">

          {/* DIABETES PREDICTION */}
          <div
            onClick={() => navigate('/diabetes-prediction')}
            className="health-card p-5 cursor-pointer hover:border-blue-400 group transition-all"
          >
            <div className="flex items-center justify-between mb-3">

              <div className="p-2.5 bg-blue-50 text-blue-600 rounded-xl group-hover:bg-blue-600 group-hover:text-white transition-colors">
                <Sparkles className="w-5 h-5" />
              </div>

              <ArrowRight className="w-4 h-4 text-slate-300 group-hover:text-blue-600 group-hover:translate-x-1 transition-all" />

            </div>

            <h4 className="font-bold text-sm text-slate-900 mb-1">
              Diabetes Risk ML
            </h4>

            <p className="text-xs text-slate-500">
              Run multi-variable clinical indicator assessment with SHAP explanations.
            </p>
          </div>

          {/* RESEARCH */}
          <div
            onClick={() => navigate('/research')}
            className="health-card p-5 cursor-pointer hover:border-teal-400 group transition-all"
          >
            <div className="flex items-center justify-between mb-3">

              <div className="p-2.5 bg-teal-50 text-teal-600 rounded-xl group-hover:bg-teal-600 group-hover:text-white transition-colors">
                <LineChart className="w-5 h-5" />
              </div>

              <ArrowRight className="w-4 h-4 text-slate-300 group-hover:text-teal-600 group-hover:translate-x-1 transition-all" />

            </div>

            <h4 className="font-bold text-sm text-slate-900 mb-1">
              Research & Model
            </h4>

            <p className="text-xs text-slate-500">
              Explore ROC curves, calibration curves, fairness audit, and limitations.
            </p>
          </div>

          {/* COMPLICATION RISKS */}
          <div
            onClick={() => navigate('/diabetes-complications')}
            className="health-card p-5 cursor-pointer hover:border-rose-400 group transition-all"
          >
            <div className="flex items-center justify-between mb-3">

              <div className="p-2.5 bg-rose-50 text-rose-600 rounded-xl group-hover:bg-rose-600 group-hover:text-white transition-colors">
                <Heart className="w-5 h-5" />
              </div>

              <ArrowRight className="w-4 h-4 text-slate-300 group-hover:text-rose-600 group-hover:translate-x-1 transition-all" />

            </div>

            <h4 className="font-bold text-sm text-slate-900 mb-1">
              Complication Risks
            </h4>

            <p className="text-xs text-slate-500">
              Evaluate kidney, eye, nerve, and cardiovascular complication probabilities.
            </p>
          </div>

          {/* DISEASE PREDICTION */}
          <div
            onClick={() => navigate('/disease-prediction')}
            className="health-card p-5 cursor-pointer hover:border-indigo-400 group transition-all"
          >
            <div className="flex items-center justify-between mb-3">

              <div className="p-2.5 bg-indigo-50 text-indigo-600 rounded-xl group-hover:bg-indigo-600 group-hover:text-white transition-colors">
                <Stethoscope className="w-5 h-5" />
              </div>

              <ArrowRight className="w-4 h-4 text-slate-300 group-hover:text-indigo-600 group-hover:translate-x-1 transition-all" />

            </div>

            <h4 className="font-bold text-sm text-slate-900 mb-1">
              Disease Symptom ML
            </h4>

            <p className="text-xs text-slate-500">
              Screen 41 health conditions using multi-symptom pattern matching.
            </p>
          </div>

        </div>
      </div>

    </div>
  );
};

export default Dashboard;
