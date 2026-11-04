// ============================================
// BoardInput — Formular dimensiuni placă
// ============================================

import React from 'react';
import { Board } from '../types/models';

interface Props {
  board: Board;
  onChange: (board: Board) => void;
}

const MATERIALS = [
  'PAL Alb 16mm',
  'PAL Alb 18mm',
  'MDF 16mm',
  'MDF 18mm',
  'MDF 22mm',
  'PAL Melaminat 18mm',
  'Placaj 12mm',
  'Altul',
];

export default function BoardInput({ board, onChange }: Props) {
  const update = (field: keyof Board, value: string | number) => {
    onChange({ ...board, [field]: value });
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-5">
      <h2 className="text-lg font-semibold text-gray-800 mb-4 flex items-center gap-2">
        <span className="text-2xl">📐</span>
        Placă Disponibilă
      </h2>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-600 mb-1">
            Lățime (mm)
          </label>
          <input
            type="number"
            value={board.width}
            onChange={(e) => update('width', Number(e.target.value))}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition"
            min={1}
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-600 mb-1">
            Înălțime (mm)
          </label>
          <input
            type="number"
            value={board.height}
            onChange={(e) => update('height', Number(e.target.value))}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition"
            min={1}
          />
        </div>
      </div>

      <div className="mt-4">
        <label className="block text-sm font-medium text-gray-600 mb-1">
          Material
        </label>
        <select
          value={board.material}
          onChange={(e) => update('material', e.target.value)}
          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition bg-white"
        >
          {MATERIALS.map((m) => (
            <option key={m} value={m}>{m}</option>
          ))}
        </select>
      </div>

      <div className="mt-3 text-sm text-gray-400">
        Suprafață: {((board.width * board.height) / 1_000_000).toFixed(2)} m²
      </div>
    </div>
  );
}
