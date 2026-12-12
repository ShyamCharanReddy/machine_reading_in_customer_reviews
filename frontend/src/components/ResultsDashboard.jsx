import React, { useState, useEffect } from 'react';
import { PieChart, Pie, Cell, Tooltip as RechartsTooltip, ResponsiveContainer, Legend } from 'recharts';
import { Database, TrendingUp, AlertCircle, Bot, Zap, Cpu, Activity, Clock, Pin, CheckCircle2 } from 'lucide-react';
import FeatureAttributions from './FeatureAttributions';
import AspectBreakdown from './AspectBreakdown';

export default function ResultsDashboard({ data, onPinBaseline, isPinnedBaseline }) {
  const [visibleSections, setVisibleSections] = useState(0);

  // Progressive loading reveal
  useEffect(() => {
    const timers = [setTimeout(() => setVisibleSections(0), 0)];

    for (let i = 1; i <= 7; i++) {
      timers.push(setTimeout(() => {
        setVisibleSections(i);
      }, i * 280));
    }

    return () => timers.forEach(clearTimeout);
  }, [data]);

  if (!data) return null;

  const {
    extraction = {},
    hybrid_scoring = {},
    pain_points = [],
    feature_attributions,
    explainability,
    aspect_breakdown = [],
    agentic_insight = '',
    telemetry,
  } = data;
  const attributionsData = feature_attributions || explainability || [];
  const dist = hybrid_scoring?.roberta_distribution || { positive: 0, neutral: 0, negative: 0 };
  const evaluation = telemetry?.evaluation;

  const pieData = [
    { name: 'Positive', value: dist.positive ?? 0, color: '#10b981' },
    { name: 'Neutral', value: dist.neutral ?? 0, color: '#9ca3af' },
    { name: 'Negative', value: dist.negative ?? 0, color: '#ef4444' },
  ];

  return (
    <div className="space-y-6">
      {/* 1. Extraction & Telemetry Header */}
      <div className={`transition-all duration-700 ease-out transform ${visibleSections >= 1 ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
        <div className="bg-white rounded-lg shadow-sm border border-gray-100 p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-blue-50 rounded-full text-blue-600">
              <Database className="h-6 w-6" />
            </div>
            <div>
              <div className="flex items-center gap-2 flex-wrap mb-1">
                <h3 className="text-sm font-medium text-gray-500">Dataset Evaluation Summary</h3>
                {extraction.is_benchmark ? (
                  <span className="px-2.5 py-0.5 bg-emerald-100 text-emerald-800 text-[10px] font-bold uppercase rounded-full tracking-wider">
                    Stanford SNAP Amazon Dataset ({extraction.benchmark_size?.toLocaleString()} Items)
                  </span>
                ) : extraction.is_custom_upload ? (
                  <span className="px-2.5 py-0.5 bg-indigo-100 text-indigo-800 text-[10px] font-bold uppercase rounded-full tracking-wider">
                    Custom Dataset
                  </span>
                ) : extraction.is_simulated ? (
                  <span className="px-2 py-0.5 bg-amber-100 text-amber-700 text-[10px] font-bold uppercase rounded-full tracking-wider animate-pulse">
                    Simulated Fallback
                  </span>
                ) : (
                  <span className="px-2 py-0.5 bg-blue-100 text-blue-700 text-[10px] font-bold uppercase rounded-full tracking-wider">
                    Live Scraped
                  </span>
                )}
              </div>
              <p className="text-gray-900 text-sm">
                Evaluated <span className="font-bold text-base text-indigo-600">{(extraction.total_reviews_scraped ?? 0).toLocaleString()}</span> reviews from <span className="font-semibold">{extraction.source_domain}</span>.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-5 flex-wrap border-t md:border-t-0 md:border-l border-gray-100 pt-3 md:pt-0 md:pl-6">
            {telemetry && (
              <>
                <div>
                  <span className="text-xs text-gray-500 block">Throughput</span>
                  <span className="text-lg font-bold text-emerald-600 flex items-center gap-1">
                    <Zap className="h-4 w-4" /> {telemetry.throughput_reviews_per_sec} <span className="text-xs font-normal text-gray-500">rev/s</span>
                  </span>
                </div>
                <div>
                  <span className="text-xs text-gray-500 block">p95 Latency</span>
                  <span className="text-lg font-bold text-gray-800 flex items-center gap-1">
                    <Clock className="h-4 w-4 text-blue-500" /> {telemetry.p95_latency_ms} <span className="text-xs font-normal text-gray-500">ms</span>
                  </span>
                </div>
              </>
            )}
            {onPinBaseline && (
              <button
                type="button"
                onClick={onPinBaseline}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold border transition-colors ${
                  isPinnedBaseline
                    ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                    : 'bg-gray-50 hover:bg-indigo-50 text-gray-700 hover:text-indigo-700 border-gray-200'
                }`}
              >
                {isPinnedBaseline ? <CheckCircle2 className="h-3.5 w-3.5" /> : <Pin className="h-3.5 w-3.5" />}
                {isPinnedBaseline ? 'Pinned as Baseline A' : 'Pin for Comparison'}
              </button>
            )}
          </div>
        </div>
      </div>

      {/* 2. Enterprise Telemetry Card */}
      {telemetry && (
        <div className={`transition-all duration-700 ease-out transform ${visibleSections >= 2 ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
          <div className="bg-gradient-to-r from-gray-900 via-indigo-950 to-gray-900 text-white rounded-lg p-5 shadow-sm border border-indigo-900">
            <div className="flex items-center justify-between mb-3 border-b border-gray-800 pb-3 flex-wrap gap-2">
              <div className="flex items-center gap-2">
                <Activity className="h-4 w-4 text-indigo-400" />
                <h4 className="text-xs font-bold uppercase tracking-wider text-indigo-300">
                  Performance, Routing & Evaluation Telemetry
                </h4>
              </div>
              <span className="text-xs text-gray-400 flex items-center gap-1">
                <Cpu className="h-3.5 w-3.5 text-indigo-400" /> {telemetry.hardware?.mode || 'Hardware-Aware Mode'}
              </span>
            </div>

            <div className={`grid grid-cols-2 ${evaluation ? 'sm:grid-cols-5' : 'sm:grid-cols-4'} gap-4 text-center`}>
              <div className="bg-gray-800/60 p-2.5 rounded border border-gray-700/50">
                <span className="text-[11px] text-gray-400 block">Total Pipeline Latency</span>
                <span className="text-base font-bold text-white">{(telemetry.total_latency_ms / 1000).toFixed(2)}s</span>
              </div>
              <div className="bg-gray-800/60 p-2.5 rounded border border-gray-700/50">
                <span className="text-[11px] text-gray-400 block">p50 / p95 (per-item)</span>
                <span className="text-base font-bold text-indigo-300">{telemetry.p50_latency_ms} / {telemetry.p95_latency_ms} ms</span>
              </div>
              <div className="bg-gray-800/60 p-2.5 rounded border border-gray-700/50">
                <span className="text-[11px] text-gray-400 block">Tier-1 VADER Resolved</span>
                <span className="text-base font-bold text-emerald-400">{telemetry.routing?.vader_resolved_pct ?? 0}%</span>
              </div>
              <div className="bg-gray-800/60 p-2.5 rounded border border-gray-700/50">
                <span className="text-[11px] text-gray-400 block">Tier-2 RoBERTa Routed</span>
                <span className="text-base font-bold text-amber-400">{telemetry.routing?.roberta_routed_pct ?? 0}%</span>
              </div>
              {evaluation && (
                <div className="bg-gray-800/60 p-2.5 rounded border border-emerald-700/50 col-span-2 sm:col-span-1">
                  <span className="text-[11px] text-gray-400 block">Rating Accuracy / Macro-F1</span>
                  <span className="text-base font-bold text-emerald-300">
                    {evaluation.accuracy_pct}% / {evaluation.macro_f1}
                  </span>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* 3. Hybrid Scoring */}
        <div className={`transition-all duration-700 ease-out transform ${visibleSections >= 3 ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
          <div className="bg-white rounded-lg shadow-sm border border-gray-100 p-6 h-full flex flex-col">
            <div className="flex items-center gap-2 mb-4">
              <TrendingUp className="h-5 w-5 text-indigo-500" />
              <h3 className="text-md font-semibold text-gray-800">Hybrid Scoring Profile</h3>
            </div>

            <div className="grid grid-cols-2 gap-4 mb-4">
              <div className="bg-gray-50 rounded p-3">
                <div className="text-xs text-gray-500 mb-1">Mean Compound</div>
                <div className="text-xl font-bold">{hybrid_scoring.vader_compound}</div>
              </div>
              <div className="bg-gray-50 rounded p-3">
                <div className="text-xs text-gray-500 mb-1">Final Verdict</div>
                <div className={`text-xl font-bold ${hybrid_scoring.final_prediction === 'Positive' ? 'text-emerald-600' : hybrid_scoring.final_prediction === 'Negative' ? 'text-red-600' : 'text-gray-600'}`}>
                  {hybrid_scoring.final_prediction}
                </div>
              </div>
            </div>

            <div className="flex-1 w-full h-48 min-h-[200px]">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={80}
                    paddingAngle={5}
                    dataKey="value"
                  >
                    {pieData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <RechartsTooltip formatter={(val) => `${val}%`} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* 4. Discovered Themes (LDA) & 5. Feature Attributions */}
        <div className={`flex flex-col gap-6 transition-all duration-700 ease-out transform ${visibleSections >= 4 ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
          <div className="bg-white rounded-lg shadow-sm border border-gray-100 p-6">
            <div className="flex items-center gap-2 mb-4">
              <AlertCircle className="h-5 w-5 text-amber-500" />
              <div>
                <h3 className="text-md font-semibold text-gray-800">Targeted Friction Points (LDA)</h3>
                <p className="text-xs text-gray-500">Unsupervised topics discovered from negative consumer reviews</p>
              </div>
            </div>
            <ul className="space-y-3">
              {pain_points.map((topic, idx) => (
                <li key={idx} className="flex items-start">
                  <span className="flex-shrink-0 h-6 w-6 rounded-full bg-amber-100 text-amber-600 flex items-center justify-center text-xs font-bold mr-3">{idx + 1}</span>
                  <span className="text-sm text-gray-700 font-medium">{topic}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className={`flex-1 transition-all duration-700 ease-out transform ${visibleSections >= 5 ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
            <FeatureAttributions data={attributionsData} />
          </div>
        </div>
      </div>

      {/* 6. Aspect-Based Intelligence & Verbatim Citations */}
      {aspect_breakdown && aspect_breakdown.length > 0 && (
        <div className={`transition-all duration-700 ease-out transform ${visibleSections >= 6 ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
          <AspectBreakdown data={aspect_breakdown} />
        </div>
      )}

      {/* 7. Agentic Executive Summary */}
      <div className={`transition-all duration-1000 ease-in-out transform ${visibleSections >= 7 ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
        <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg shadow-sm border border-blue-100 p-6">
          <div className="flex items-center gap-2 mb-4">
            <Bot className="h-6 w-6 text-blue-600" />
            <h3 className="text-lg font-bold text-gray-800">Agentic Executive Summary</h3>
          </div>
          <div className="bg-white/80 rounded border border-blue-50/50 p-5 shadow-inner">
            <p className="text-gray-800 leading-relaxed font-medium italic">
              "{agentic_insight}"
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
