// ============================================
// App.tsx — Componenta principală CutOptim2D
// ============================================

import React, { useState, useCallback } from 'react';
import BoardInput from './components/BoardInput';
import PieceInput, { createEmptyPiece } from './components/PieceInput';
import AlgorithmSelector from './components/AlgorithmSelector';
import CuttingCanvas from './components/CuttingCanvas';
import ResultsPanel from './components/ResultsPanel';
import { Board, Piece, AlgorithmName, OptimizationResult } from './types/models';
import { runOptimization } from './utils/optimizer';

// Date inițiale demo
const DEFAULT_BOARD: Board = {
  id: 'board-1',
  width: 2800,
  height: 2070,
  material: 'PAL Alb 18mm',
  quantity: 1,
};

const DEFAULT_PIECES: Piece[] = [
  { id: 'p1', label: 'Ușă dulap', width: 600, height: 1800, quantity: 2, canRotate: false },
  { id: 'p2', label: 'Poliță', width: 800, height: 400, quantity: 4, canRotate: true },
  { id: 'p3', label: 'Panou lateral', width: 500, height: 2000, quantity: 2, canRotate: false },
  { id: 'p4', label: 'Blat', width: 1200, height: 600, quantity: 1, canRotate: true },
  { id: 'p5', label: 'Sertar front', width: 400, height: 200, quantity: 3, canRotate: true },
];

export default function App() {
  const [board, setBoard] = useState<Board>(DEFAULT_BOARD);
  const [pieces, setPieces] = useState<Piece[]>(DEFAULT_PIECES);
  const [selectedAlgorithms, setSelectedAlgorithms] = useState<AlgorithmName[]>(['ffdh', 'shelf', 'guillotine']);
  const [results, setResults] = useState<OptimizationResult[]>([]);
  const [activeResult, setActiveResult] = useState<number>(0);
  const [isRunning, setIsRunning] = useState(false);

  // Crează o mapă de culori per piesă (bazat pe id original)
  const pieceColorMap = new Map<string, number>();
  pieces.forEach((p, i) => pieceColorMap.set(p.id, i));

  const handleRun = useCallback(() => {
    if (pieces.length === 0 || selectedAlgorithms.length === 0) return;
    setIsRunning(true);

    // Simulăm delay mic pentru UX
    setTimeout(() => {
      const newResults: OptimizationResult[] = [];
      for (const algo of selectedAlgorithms) {
        try {
          const result = runOptimization(algo, board, pieces);
          newResults.push(result);
        } catch (err) {
          console.error(`Eroare la ${algo}:`, err);
        }
      }
      setResults(newResults);
      setActiveResult(0);
      setIsRunning(false);
    }, 100);
  }, [board, pieces, selectedAlgorithms]);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-3xl">🪵</span>
            <div>
              <h1 className="text-xl font-bold text-gray-900">CutOptim2D</h1>
              <p className="text-xs text-gray-500">Optimizare tăiere plăci MDF / PAL</p>
            </div>
          </div>
          <div className="text-xs text-gray-400">v0.1.0 — Draft</div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">

          {/* Sidebar stânga — Input */}
          <div className="lg:col-span-4 space-y-5">
            <BoardInput board={board} onChange={setBoard} />
            <PieceInput pieces={pieces} onChange={setPieces} />
            <AlgorithmSelector
              selected={selectedAlgorithms}
              onChange={setSelectedAlgorithms}
              onRun={handleRun}
              isRunning={isRunning}
            />
          </div>

          {/* Zona principală — Vizualizare + Rezultate */}
          <div className="lg:col-span-8 space-y-5">
            {/* Tabs algoritmi (când avem rezultate) */}
            {results.length > 1 && (
              <div className="flex gap-2 flex-wrap">
                {results.map((r, i) => (
                  <button
                    key={r.algorithm}
                    onClick={() => setActiveResult(i)}
                    className={`px-4 py-2 rounded-lg text-sm font-medium transition ${
                      i === activeResult
                        ? 'bg-blue-600 text-white shadow-md'
                        : 'bg-white text-gray-600 border border-gray-200 hover:bg-gray-50'
                    }`}
                  >
                    {r.algorithm}
                    <span className="ml-2 text-xs opacity-75">
                      {r.metrics.utilizationPercent}%
                    </span>
                  </button>
                ))}
              </div>
            )}

            {/* Canvas vizualizare */}
            {results.length > 0 && results[activeResult] && (
              <>
                <CuttingCanvas
                  placedBoards={results[activeResult].boards}
                  pieceColorMap={pieceColorMap}
                />

                {/* Metrici quick-view */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  <MetricCard
                    label="Utilizare"
                    value={`${results[activeResult].metrics.utilizationPercent}%`}
                    color="green"
                  />
                  <MetricCard
                    label="Deșeu"
                    value={`${results[activeResult].metrics.wastePercent}%`}
                    color="red"
                  />
                  <MetricCard
                    label="Plăci folosite"
                    value={`${results[activeResult].metrics.boardsUsed}`}
                    color="blue"
                  />
                  <MetricCard
                    label="Timp calcul"
                    value={`${results[activeResult].metrics.computeTimeMs} ms`}
                    color="gray"
                  />
                </div>
              </>
            )}

            {/* Tabel comparație (când avem ≥2 rezultate) */}
            {results.length >= 2 && <ResultsPanel results={results} />}

            {/* Stare inițială */}
            {results.length === 0 && !isRunning && (
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-12 text-center">
                <div className="text-5xl mb-4">📋</div>
                <h3 className="text-lg font-semibold text-gray-700 mb-2">
                  Configurează & Rulează
                </h3>
                <p className="text-gray-500 text-sm max-w-md mx-auto">
                  Introdu dimensiunile plăcii și piesele dorite în panoul din stânga,
                  selectează algoritmii și apasă „Rulează Optimizarea".
                </p>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}

// ---- Metric card mic ----
function MetricCard({ label, value, color }: { label: string; value: string; color: string }) {
  const colorMap: Record<string, string> = {
    green: 'bg-green-50 border-green-200 text-green-700',
    red: 'bg-red-50 border-red-200 text-red-700',
    blue: 'bg-blue-50 border-blue-200 text-blue-700',
    gray: 'bg-gray-50 border-gray-200 text-gray-700',
  };

  return (
    <div className={`rounded-lg border p-3 ${colorMap[color]}`}>
      <div className="text-xs font-medium opacity-70">{label}</div>
      <div className="text-lg font-bold mt-0.5">{value}</div>
    </div>
  );
}
