// ============================================
// CuttingCanvas — Vizualizare plan de tăiere
// ============================================

import React, { useRef, useEffect } from 'react';
import { PlacedBoard } from '../types/models';
import { getPieceColor } from '../utils/optimizer';

interface Props {
  placedBoards: PlacedBoard[];
  pieceColorMap: Map<string, number>;
}

export default function CuttingCanvas({ placedBoards, pieceColorMap }: Props) {
  if (placedBoards.length === 0) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-5 flex items-center justify-center h-64">
        <p className="text-gray-400 italic">
          Rulează optimizarea pentru a vedea planul de tăiere
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {placedBoards.map((pb) => (
        <BoardCanvas key={pb.boardIndex} placedBoard={pb} pieceColorMap={pieceColorMap} />
      ))}
    </div>
  );
}

function BoardCanvas({ placedBoard, pieceColorMap }: { placedBoard: PlacedBoard; pieceColorMap: Map<string, number> }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const { board, placements, boardIndex } = placedBoard;

  // Calculăm scala pentru a încăpea în container
  const maxWidth = 700;
  const maxHeight = 500;
  const scale = Math.min(maxWidth / board.width, maxHeight / board.height);
  const cw = Math.ceil(board.width * scale);
  const ch = Math.ceil(board.height * scale);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // Fundal placă
    ctx.fillStyle = '#f3f0eb';
    ctx.fillRect(0, 0, cw, ch);

    // Border placă
    ctx.strokeStyle = '#94a3b8';
    ctx.lineWidth = 2;
    ctx.strokeRect(0, 0, cw, ch);

    // Desenăm piesele
    for (const p of placements) {
      const x = p.x * scale;
      const y = p.y * scale;
      const w = p.width * scale;
      const h = p.height * scale;

      // Obținem indexul original al piesei (fără _N suffix)
      const basePieceId = p.pieceId.replace(/_\d+$/, '');
      const colorIdx = pieceColorMap.get(basePieceId) ?? 0;
      const color = getPieceColor(colorIdx);

      // Fill
      ctx.fillStyle = color + '40'; // 25% opacity
      ctx.fillRect(x, y, w, h);

      // Border
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.5;
      ctx.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1);

      // Text — label + dimensiuni
      ctx.fillStyle = '#1f2937';
      ctx.font = `${Math.max(10, Math.min(14, w / 8))}px sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';

      const label = p.label || basePieceId;
      const dimText = `${p.width}×${p.height}`;

      if (w > 40 && h > 25) {
        ctx.fillText(label, x + w / 2, y + h / 2 - 7, w - 8);
        ctx.font = `${Math.max(8, Math.min(11, w / 10))}px sans-serif`;
        ctx.fillStyle = '#6b7280';
        ctx.fillText(dimText, x + w / 2, y + h / 2 + 8, w - 8);
      }

      // Indicator rotire
      if (p.rotated) {
        ctx.fillStyle = '#f59e0b';
        ctx.font = '10px sans-serif';
        ctx.textAlign = 'left';
        ctx.fillText('↻', x + 3, y + 12);
      }
    }

    // Dimensiuni placă pe margine
    ctx.fillStyle = '#64748b';
    ctx.font = '11px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(`${board.width} mm`, cw / 2, ch + 14);
    ctx.save();
    ctx.translate(-14, ch / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText(`${board.height} mm`, 0, 0);
    ctx.restore();

  }, [placedBoard, cw, ch, scale, pieceColorMap]);

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-5">
      <h3 className="text-sm font-semibold text-gray-700 mb-3">
        Placă #{boardIndex + 1} — {board.material}
      </h3>
      <div className="flex justify-center overflow-auto">
        <canvas
          ref={canvasRef}
          width={cw}
          height={ch}
          className="border border-gray-300 rounded"
          style={{ maxWidth: '100%' }}
        />
      </div>
      <div className="mt-2 text-xs text-gray-400 text-center">
        {placements.length} piese amplasate
      </div>
    </div>
  );
}
