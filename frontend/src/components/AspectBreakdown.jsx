import React from 'react';
import { Layers, MessageSquareQuote } from 'lucide-react';

export default function AspectBreakdown({ data }) {
  if (!data || data.length === 0) return null;

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-100 p-6">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Layers className="h-5 w-5 text-indigo-600" />
          <div>
            <h3 className="text-md font-semibold text-gray-800">
              Aspect-Based Intelligence & Verbatim Evidence
            </h3>
            <p className="text-xs text-gray-500">
              Sentiment breakdown per product dimension with citation-grounded customer quotes
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {data.map((item) => {
          const badgeClasses =
            item.dominant_sentiment === 'Negative'
              ? 'bg-red-100 text-red-700'
              : item.dominant_sentiment === 'Positive'
              ? 'bg-emerald-100 text-emerald-700'
              : 'bg-amber-100 text-amber-700';

          return (
            <div
              key={item.aspect}
              className="border border-gray-100 rounded-lg p-4 bg-gray-50/60 flex flex-col justify-between gap-3"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span className="text-sm font-semibold text-gray-800">{item.aspect}</span>
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-gray-500">{item.mentions} mentions</span>
                    <span className={`px-2 py-0.5 text-[10px] font-bold uppercase rounded-full ${badgeClasses}`}>
                      {item.dominant_sentiment}
                    </span>
                  </div>
                </div>

                {/* Stacked sentiment bar */}
                <div className="w-full h-2.5 bg-gray-200 rounded-full overflow-hidden flex mb-1.5">
                  <div
                    className="bg-emerald-500 h-full"
                    style={{ width: `${item.positive_pct}%` }}
                    title={`Positive: ${item.positive_pct}%`}
                  />
                  <div
                    className="bg-gray-400 h-full"
                    style={{ width: `${item.neutral_pct}%` }}
                    title={`Neutral: ${item.neutral_pct}%`}
                  />
                  <div
                    className="bg-red-500 h-full"
                    style={{ width: `${item.negative_pct}%` }}
                    title={`Negative: ${item.negative_pct}%`}
                  />
                </div>
                <div className="flex justify-between text-[11px] text-gray-500">
                  <span className="text-emerald-700 font-medium">{item.positive_pct}% Pos</span>
                  <span>{item.neutral_pct}% Neu</span>
                  <span className="text-red-600 font-medium">{item.negative_pct}% Neg</span>
                </div>
              </div>

              {item.quotes && item.quotes.length > 0 && (
                <div className="space-y-2 border-t border-gray-200/70 pt-2.5">
                  {item.quotes.map((q, idx) => {
                    const qBadge =
                      q.sentiment === 'negative'
                        ? 'text-red-700 bg-red-50 border-red-200'
                        : q.sentiment === 'positive'
                        ? 'text-emerald-700 bg-emerald-50 border-emerald-200'
                        : 'text-gray-600 bg-gray-100 border-gray-200';
                    return (
                      <div key={idx} className="text-xs text-gray-700 bg-white p-2.5 rounded border border-gray-100">
                        <div className="flex items-center justify-between gap-2 mb-1">
                          <span className="inline-flex items-center gap-1 text-[10px] font-semibold uppercase text-gray-400">
                            <MessageSquareQuote className="h-3 w-3" /> Evidence
                          </span>
                          <span className={`px-1.5 py-0.5 text-[10px] font-semibold rounded border ${qBadge}`}>
                            {q.sentiment} ({Math.round((q.confidence ?? 0) * 100)}%)
                          </span>
                        </div>
                        <p className="italic text-gray-600 leading-relaxed">"{q.text}"</p>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
