// ============================================
// Tipuri de date pentru CutOptim2D
// ============================================

/** Placă disponibilă (stoc) */
export interface Board {
  id: string;
  width: number;      // mm
  height: number;     // mm
  material: string;   // ex: "MDF 18mm", "PAL Alb 16mm"
  quantity: number;
}

/** Piesă de decupat */
export interface Piece {
  id: string;
  label: string;      // ex: "Ușă dulap", "Poliță"
  width: number;      // mm
  height: number;     // mm
  quantity: number;
  canRotate: boolean;
}

/** Amplasarea unei piese pe o placă */
export interface Placement {
  pieceId: string;
  label: string;
  x: number;
  y: number;
  width: number;
  height: number;
  rotated: boolean;
}

/** Placă cu piese amplasate */
export interface PlacedBoard {
  boardIndex: number;
  board: Board;
  placements: Placement[];
}

/** Metrici de optimizare */
export interface Metrics {
  utilizationPercent: number;
  wastePercent: number;
  wasteArea: number;        // mm²
  boardsUsed: number;
  computeTimeMs: number;
}

/** Rezultat complet al unui algoritm */
export interface OptimizationResult {
  algorithm: string;
  boards: PlacedBoard[];
  metrics: Metrics;
}

/** Numele algoritmilor disponibili */
export type AlgorithmName = 'ffdh' | 'shelf' | 'guillotine';
