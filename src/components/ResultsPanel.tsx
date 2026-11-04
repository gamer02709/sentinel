// ============================================
// ResultsPanel — Metrici și comparație algoritmi
// ============================================

import React from 'react';
import { OptimizationResult } from '../types/models';

interface Props {
  results: OptimizationResult[];
}

export default function ResultsPanel({ results }: Props) {
  if (results.length === 0) return null;

  // Găsim cel mai bun după grad de utilizare
  const best = results.reduce((a, b) =>
    a.metrics.utilizationPercent >= b.metrics.utilizationPercent ? a : b
  );

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-5">
      <h2 className="text-lg font-semibold text-gray-800 mb-4 flex items-center gap-2">
        <span className="text-2xl">📊</span>
        Rezultate Comparație
      </h2>

      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-200">
              <th className="text-left py-2 px-3 text-gray-500 font-medium">Algoritm</th>
              <th className="text-right py-2 px-3 text-gray-500 font-medium">Utilizare</th>
              <th className="text-right py-2 px-3 text-gray-500 font-medium">Deșeu</th>
              <th className="text-right py-2 px-3 text-gray-500 font-medium">Deșeu (m²)</th>
              <th className="text-right py-2 px-3 text-gray-500 font-medium">Plăci</th>
              <th className="text-right py-2 px-3 text-gray-500 font-medium">Timp</th>
            </tr>
          </thead>
          <tbody>
            {results.map((r) => {
              const isBest = r.algorithm === best.algorithm;
              return (
                <tr
                  key={r.algorithm}
                  className={`border-b border-gray-100 ${isBest ? 'bg-green-50' : ''}`}
                >
                  <td className="py-2.5 px-3 font-medium text-gray-800">
                    {isBest && <span className="mr-1">🏆</span>}
                    {r.algorithm}
                  </td>
                  <td className="text-right py-2.5 px-3">
                    <UtilizationBar value={r.metrics.utilizationPercent} />
                  </td>
                  <td className="text-right py-2.5 px-3 text-gray-600">
                    {r.metrics.wastePercent}%
                  </td>
                  <td className="text-right py-2.5 px-3 text-gray-600">
                    {(r.metrics.wasteArea / 1_000_000).toFixed(3)}
                  </td>
                  <td className="text-right py-2.5 px-3 text-gray-600">
                    {r.metrics.boardsUsed}
                  </td>
                  <td className="text-right py-2.5 px-3 text-gray-400 font-mono text-xs">
                    {r.metrics.computeTimeMs} ms
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Barchart simplu */}
      <div className="mt-6">
        <h3 className="text-sm font-semibold text-gray-600 mb-3">Comparație vizuală — Grad de utilizare (%)</h3>
        <div className="space-y-2">
          {results.map((r) => {
            const isBest = r.algorithm === best.algorithm;
            return (
              <div key={r.algorithm} className="flex items-center gap-3">
                <span className="text-xs text-gray-500 w-48 text-right truncate">{r.algorithm}</span>
                <div className="flex-1 bg-gray-100 rounded-full h-5 overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-500 ${
                      isBest ? 'bg-green-500' : 'bg-blue-400'
                    }`}
                    style={{ width: `${r.metrics.utilizationPercent}%` }}
                  />
                </div>
                <span className={`text-sm font-semibold w-14 text-right ${isBest ? 'text-green-600' : 'text-gray-600'}`}>
                  {r.metrics.utilizationPercent}%
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

function UtilizationBar({ value }: { value: number }) {
  const color = value >= 85 ? 'text-green-600' : value >= 70 ? 'text-yellow-600' : 'text-red-500';
  return (
    <span className={`font-semibold ${color}`}>
      {value}%
    </span>
  );
}
