import React from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { ShieldCheck } from 'lucide-react';

export default function FeatureAttributions({ data }) {
  if (!data || data.length === 0) return null;

  const chartData = data.map(entry => {
    const rawScore = entry.attributionScore ?? entry.shapValue ?? 0;
    return {
      word: entry.word,
      importance: Math.abs(rawScore),
      coefficient: rawScore
    };
  });

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-100 p-6 h-full flex flex-col">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-emerald-600" />
            <h3 className="text-md font-semibold text-gray-800">Feature Attributions (Logistic XAI)</h3>
          </div>
          <p className="text-xs text-gray-500 mt-1">
            Top n-grams penalizing customer sentiment (TF-IDF log-odds weights)
          </p>
        </div>
      </div>
      
      <div className="flex-1 w-full h-64 min-h-[220px]">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart layout="vertical" data={chartData} margin={{ top: 5, right: 20, left: 10, bottom: 5 }}>
            <XAxis type="number" hide />
            <YAxis 
              dataKey="word" 
              type="category" 
              width={120}
              axisLine={false} 
              tickLine={false}
              tick={{ fontSize: 12, fill: '#374151' }}
            />
            <Tooltip 
              cursor={{ fill: 'rgba(239, 68, 68, 0.05)' }}
              formatter={(val, name, props) => [`Coefficient: ${props?.payload?.coefficient ?? val}`, 'Attribution Impact']}
            />
            <Bar dataKey="importance" radius={[0, 4, 4, 0]}>
              {chartData.map((entry, index) => (
                <Cell key={`cell-${index}`} fill="#ef4444" opacity={0.75 + (index * 0.05)} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
