// ============================================
// PieceInput — Lista de piese de tăiat
// ============================================

import React from 'react';
import { Piece } from '../types/models';

interface Props {
  pieces: Piece[];
  onChange: (pieces: Piece[]) => void;
}

let nextId = 1;

export function createEmptyPiece(): Piece {
  return {
    id: `p${nextId++}`,
    label: '',
    width: 400,
    height: 300,
    quantity: 1,
    canRotate: true,
  };
}

export default function PieceInput({ pieces, onChange }: Props) {
  const addPiece = () => {
    onChange([...pieces, createEmptyPiece()]);
  };

  const removePiece = (index: number) => {
    onChange(pieces.filter((_, i) => i !== index));
  };

  const updatePiece = (index: number, field: keyof Piece, value: string | number | boolean) => {
    const updated = [...pieces];
    updated[index] = { ...updated[index], [field]: value };
    onChange(updated);
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-5">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-gray-800 flex items-center gap-2">
          <span className="text-2xl">✂️</span>
          Piese de Tăiat
        </h2>
        <button
          onClick={addPiece}
          className="px-3 py-1.5 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 transition flex items-center gap-1"
        >
          <span>+</span> Adaugă
        </button>
      </div>

      {pieces.length === 0 && (
        <p className="text-gray-400 text-sm italic">
          Nicio piesă adăugată. Click „Adaugă" pentru a începe.
        </p>
      )}

      <div className="space-y-3 max-h-[400px] overflow-y-auto pr-1">
        {pieces.map((piece, i) => (
          <div
            key={piece.id}
            className="border border-gray-200 rounded-lg p-3 bg-gray-50 hover:bg-gray-100 transition"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-mono text-gray-400">#{i + 1}</span>
              <button
                onClick={() => removePiece(i)}
                className="text-red-400 hover:text-red-600 text-sm transition"
                title="Șterge piesa"
              >
                ✕
              </button>
            </div>

            <div className="grid grid-cols-4 gap-2">
              <div className="col-span-2">
                <input
                  type="text"
                  placeholder="Denumire (ex: Poliță)"
                  value={piece.label}
                  onChange={(e) => updatePiece(i, 'label', e.target.value)}
                  className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>
              <div>
                <input
                  type="number"
                  placeholder="L (mm)"
                  value={piece.width}
                  onChange={(e) => updatePiece(i, 'width', Number(e.target.value))}
                  className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  min={1}
                />
              </div>
              <div>
                <input
                  type="number"
                  placeholder="Î (mm)"
                  value={piece.height}
                  onChange={(e) => updatePiece(i, 'height', Number(e.target.value))}
                  className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  min={1}
                />
              </div>
            </div>

            <div className="flex items-center gap-4 mt-2">
              <div className="flex items-center gap-2">
                <label className="text-xs text-gray-500">Buc:</label>
                <input
                  type="number"
                  value={piece.quantity}
                  onChange={(e) => updatePiece(i, 'quantity', Math.max(1, Number(e.target.value)))}
                  className="w-16 px-2 py-1 text-sm border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  min={1}
                />
              </div>
              <label className="flex items-center gap-1.5 text-xs text-gray-500 cursor-pointer">
                <input
                  type="checkbox"
                  checked={piece.canRotate}
                  onChange={(e) => updatePiece(i, 'canRotate', e.target.checked)}
                  className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                Rotire 90°
              </label>
            </div>
          </div>
        ))}
      </div>

      {pieces.length > 0 && (
        <div className="mt-3 text-sm text-gray-400 flex justify-between">
          <span>{pieces.length} tipuri de piese</span>
          <span>{pieces.reduce((s, p) => s + p.quantity, 0)} bucăți total</span>
        </div>
      )}
    </div>
  );
}
