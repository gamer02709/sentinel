// ============================================
// AlgorithmSelector — Selectare algoritmi de comparat
// ============================================

import React from 'react';
import { AlgorithmName } from '../types/models';

interface Props {
  selected: AlgorithmName[];
  onChange: (selected: AlgorithmName[]) => void;
  onRun: () => void;
  isRunning: boolean;
}

const ALGORITHMS: { id: AlgorithmName; name: string; description: string }[] = [
  {
    id: 'ffdh',
    name: 'First Fit Decreasing Height',
    description: 'Sortează piesele descrescător după înălțime, le plasează pe rafturi.',
  },
  {
    id: 'shelf',
    name: 'Shelf Best Fit',
    description: 'Rafturi cu best-fit pe înălțime — minimizează spațiul vertical pierdut.',
  },
  {
    id: 'guillotine',
    name: 'Guillotine Best Area',
    description: 'Tăieturi în linie dreaptă — realist pentru fabrici. Alege zona cu cel mai mic spațiu rezidual.',
  },
];

export default function AlgorithmSelector({ selected, onChange, onRun, isRunning }: Props) {
  const toggle = (id: AlgorithmName) => {
    if (selected.includes(id)) {
      onChange(selected.filter((s) => s !== id));
    } else {
      onChange([...selected, id]);
    }
  };

  const selectAll = () => onChange(ALGORITHMS.map((a) => a.id));

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-5">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-gray-800 flex items-center gap-2">
          <span className="text-2xl">⚙️</span>
          Algoritmi
        </h2>
        <button
          onClick={selectAll}
          className="text-xs text-blue-500 hover:text-blue-700 transition"
        >
          Selectează toți
        </button>
      </div>

      <div className="space-y-2">
        {ALGORITHMS.map((algo) => (
          <label
            key={algo.id}
            className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer transition border ${
              selected.includes(algo.id)
                ? 'border-blue-300 bg-blue-50'
                : 'border-gray-200 bg-gray-50 hover:bg-gray-100'
            }`}
          >
            <input
              type="checkbox"
              checked={selected.includes(algo.id)}
              onChange={() => toggle(algo.id)}
              className="mt-0.5 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
            />
            <div>
              <div className="text-sm font-medium text-gray-800">{algo.name}</div>
              <div className="text-xs text-gray-500 mt-0.5">{algo.description}</div>
            </div>
          </label>
        ))}
      </div>

      <button
        onClick={onRun}
        disabled={selected.length === 0 || isRunning}
        className={`mt-4 w-full py-2.5 rounded-lg font-semibold text-white transition ${
          selected.length === 0 || isRunning
            ? 'bg-gray-300 cursor-not-allowed'
            : 'bg-green-600 hover:bg-green-700 active:bg-green-800'
        }`}
      >
        {isRunning ? '⏳ Se calculează...' : '▶ Rulează Optimizarea'}
      </button>
    </div>
  );
}
