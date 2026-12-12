import React from 'react';
import { GitCompare, X } from 'lucide-react';

export default function ComparisonView({ baseline, challenger, onClear }) {
  if (!baseline || !challenger) return null;

  const renderCard = (label, item, accent) => {
    const dist = item.hybrid_scoring?.roberta_distribution || {};
    const topAspect = item.aspect_breakdown?.[0];
    return (
      <div className={`bg-white rounded-lg border ${accent} p-5 shadow-sm space-y-4`}>
        <div className="flex items-start justify-between gap-2 border-b border-gray-100 pb-3">
          <div>
            <span className="text-[11px] font-bold uppercase tracking-wider text-indigo-600 block">{label}</span>
            <h4 className="text-sm font-bold text-gray-900 mt-0.5">{item.extraction?.source_domain}</h4>
          </div>
          <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-gray-100 text-gray-700">
            {(item.extraction?.total_reviews_scraped ?? 0).toLocaleString()} reviews
          </span>
        </div>

        <div className="grid grid-cols-3 gap-2 text-center">
          <div className="bg-emerald-50 rounded p-2">
            <span className="text-[11px] text-emerald-700 block">Positive</span>
            <span className="text-lg font-bold text-emerald-700">{dist.positive ?? 0}%</span>
          </div>
          <div className="bg-gray-50 rounded p-2">
            <span className="text-[11px] text-gray-600 block">Neutral</span>
            <span className="text-lg font-bold text-gray-700">{dist.neutral ?? 0}%</span>
          </div>
          <div className="bg-red-50 rounded p-2">
            <span className="text-[11px] text-red-700 block">Negative</span>
            <span className="text-lg font-bold text-red-600">{dist.negative ?? 0}%</span>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 text-xs">
          <div className="bg-gray-50 p-2.5 rounded">
            <span className="text-gray-500 block">Verdict / Mean VADER</span>
            <span className="font-bold text-gray-800">
              {item.hybrid_scoring?.final_prediction} ({item.hybrid_scoring?.vader_compound})
            </span>
          </div>
          <div className="bg-gray-50 p-2.5 rounded">
            <span className="text-gray-500 block">Throughput / p95</span>
            <span className="font-bold text-gray-800">
              {item.telemetry?.throughput_reviews_per_sec ?? '-'} rev/s · {item.telemetry?.p95_latency_ms ?? '-'} ms
            </span>
          </div>
        </div>

        {topAspect && (
          <div className="text-xs bg-amber-50/70 border border-amber-100 rounded p-2.5">
            <span className="font-semibold text-amber-800">Top Friction Aspect: </span>
            <span className="text-gray-700">
              {topAspect.aspect} ({topAspect.negative_pct}% neg / {topAspect.mentions} mentions)
            </span>
          </div>
        )}

        <div>
          <span className="text-xs font-semibold text-gray-600 block mb-1">Top Pain Points (LDA)</span>
          <ul className="text-xs text-gray-600 space-y-1">
            {(item.pain_points || []).slice(0, 3).map((tp, idx) => (
              <li key={idx} className="truncate">• {tp}</li>
            ))}
          </ul>
        </div>
      </div>
    );
  };

  const posDelta =
    (challenger.hybrid_scoring?.roberta_distribution?.positive ?? 0) -
    (baseline.hybrid_scoring?.roberta_distribution?.positive ?? 0);
  const negDelta =
    (challenger.hybrid_scoring?.roberta_distribution?.negative ?? 0) -
    (baseline.hybrid_scoring?.roberta_distribution?.negative ?? 0);

  return (
    <div className="bg-indigo-50/60 border border-indigo-200 rounded-lg p-6 mb-8">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div className="flex items-center gap-2">
          <GitCompare className="h-5 w-5 text-indigo-600" />
          <div>
            <h3 className="text-md font-bold text-gray-900">Side-by-Side Comparison (Baseline A vs. Challenger B)</h3>
            <p className="text-xs text-gray-600">
              Delta (B − A):{' '}
              <span className={posDelta >= 0 ? 'text-emerald-700 font-semibold' : 'text-red-600 font-semibold'}>
                {posDelta >= 0 ? `+${posDelta}%` : `${posDelta}%`} Positive
              </span>{' '}
              ·{' '}
              <span className={negDelta <= 0 ? 'text-emerald-700 font-semibold' : 'text-red-600 font-semibold'}>
                {negDelta >= 0 ? `+${negDelta}%` : `${negDelta}%`} Negative
              </span>
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={onClear}
          className="inline-flex items-center gap-1 text-xs font-medium text-gray-600 hover:text-gray-900 bg-white px-2.5 py-1.5 rounded border border-gray-200"
        >
          <X className="h-3.5 w-3.5" /> Clear Comparison
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {renderCard('Baseline A', baseline, 'border-indigo-200')}
        {renderCard('Challenger B', challenger, 'border-blue-200')}
      </div>
    </div>
  );
}
