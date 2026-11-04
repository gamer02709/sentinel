// ============================================
// Algoritmi de optimizare 2D — rulează client-side
// ============================================

import { Board, Piece, Placement, PlacedBoard, OptimizationResult, AlgorithmName } from '../types/models';

// ---- Utilitar: expandăm piesele pe baza cantității ----
function expandPieces(pieces: Piece[]): Piece[] {
  const expanded: Piece[] = [];
  for (const p of pieces) {
    for (let i = 0; i < p.quantity; i++) {
      expanded.push({ ...p, id: `${p.id}_${i}`, quantity: 1 });
    }
  }
  return expanded;
}

// ---- Generare ID unic ----
let _colorIdx = 0;
const COLORS = [
  '#3B82F6', '#EF4444', '#10B981', '#F59E0B', '#8B5CF6',
  '#EC4899', '#06B6D4', '#84CC16', '#F97316', '#6366F1',
  '#14B8A6', '#E11D48', '#A855F7', '#0EA5E9', '#D946EF',
];

export function getPieceColor(index: number): string {
  return COLORS[index % COLORS.length];
}

// ============================================
// 1. FFDH — First Fit Decreasing Height
// ============================================
function solveFFDH(board: Board, pieces: Piece[]): PlacedBoard[] {
  const all = expandPieces(pieces);
  // Sortăm descrescător după înălțime
  all.sort((a, b) => b.height - a.height);

  const results: PlacedBoard[] = [];
  let remaining = [...all];
  let boardIdx = 0;

  while (remaining.length > 0) {
    const placements: Placement[] = [];
    // Shelves: fiecare shelf are un y, o înălțime, și un cursor x
    const shelves: { y: number; height: number; x: number }[] = [];
    const notPlaced: Piece[] = [];

    for (const piece of remaining) {
      let placed = false;
      const pw = piece.width;
      const ph = piece.height;

      // Încearcă pe fiecare shelf existent
      for (const shelf of shelves) {
        if (pw <= board.width - shelf.x && ph <= shelf.height) {
          placements.push({
            pieceId: piece.id,
            label: piece.label,
            x: shelf.x,
            y: shelf.y,
            width: pw,
            height: ph,
            rotated: false,
          });
          shelf.x += pw;
          placed = true;
          break;
        }
        // Încearcă rotit
        if (piece.canRotate && ph <= board.width - shelf.x && pw <= shelf.height) {
          placements.push({
            pieceId: piece.id,
            label: piece.label,
            x: shelf.x,
            y: shelf.y,
            width: ph,
            height: pw,
            rotated: true,
          });
          shelf.x += ph;
          placed = true;
          break;
        }
      }

      if (!placed) {
        // Crează shelf nou
        const shelfY = shelves.length === 0 ? 0 : shelves[shelves.length - 1].y + shelves[shelves.length - 1].height;
        if (shelfY + ph <= board.height && pw <= board.width) {
          shelves.push({ y: shelfY, height: ph, x: pw });
          placements.push({
            pieceId: piece.id,
            label: piece.label,
            x: 0,
            y: shelfY,
            width: pw,
            height: ph,
            rotated: false,
          });
          placed = true;
        } else if (piece.canRotate && shelfY + pw <= board.height && ph <= board.width) {
          shelves.push({ y: shelfY, height: pw, x: ph });
          placements.push({
            pieceId: piece.id,
            label: piece.label,
            x: 0,
            y: shelfY,
            width: ph,
            height: pw,
            rotated: true,
          });
          placed = true;
        }
      }

      if (!placed) {
        notPlaced.push(piece);
      }
    }

    results.push({
      boardIndex: boardIdx++,
      board,
      placements,
    });
    remaining = notPlaced;
  }

  return results;
}

// ============================================
// 2. Shelf Best Fit
// ============================================
function solveShelfBestFit(board: Board, pieces: Piece[]): PlacedBoard[] {
  const all = expandPieces(pieces);
  all.sort((a, b) => (b.width * b.height) - (a.width * a.height));

  const results: PlacedBoard[] = [];
  let remaining = [...all];
  let boardIdx = 0;

  while (remaining.length > 0) {
    const placements: Placement[] = [];
    const shelves: { y: number; height: number; x: number; wastedHeight: number }[] = [];
    const notPlaced: Piece[] = [];

    for (const piece of remaining) {
      let placed = false;
      let bestShelfIdx = -1;
      let bestWaste = Infinity;
      let useRotated = false;

      // Caută shelf-ul cu cel mai puțin spațiu pierdut pe înălțime
      for (let i = 0; i < shelves.length; i++) {
        const shelf = shelves[i];
        // Normal
        if (piece.width <= board.width - shelf.x && piece.height <= shelf.height) {
          const waste = shelf.height - piece.height;
          if (waste < bestWaste) {
            bestWaste = waste;
            bestShelfIdx = i;
            useRotated = false;
          }
        }
        // Rotit
        if (piece.canRotate && piece.height <= board.width - shelf.x && piece.width <= shelf.height) {
          const waste = shelf.height - piece.width;
          if (waste < bestWaste) {
            bestWaste = waste;
            bestShelfIdx = i;
            useRotated = true;
          }
        }
      }

      if (bestShelfIdx >= 0) {
        const shelf = shelves[bestShelfIdx];
        const pw = useRotated ? piece.height : piece.width;
        const ph = useRotated ? piece.width : piece.height;
        placements.push({
          pieceId: piece.id,
          label: piece.label,
          x: shelf.x,
          y: shelf.y,
          width: pw,
          height: ph,
          rotated: useRotated,
        });
        shelf.x += pw;
        placed = true;
      }

      if (!placed) {
        const shelfY = shelves.length === 0 ? 0 : shelves[shelves.length - 1].y + shelves[shelves.length - 1].height;
        const pw = piece.width;
        const ph = piece.height;
        if (shelfY + ph <= board.height && pw <= board.width) {
          shelves.push({ y: shelfY, height: ph, x: pw, wastedHeight: 0 });
          placements.push({
            pieceId: piece.id,
            label: piece.label,
            x: 0,
            y: shelfY,
            width: pw,
            height: ph,
            rotated: false,
          });
          placed = true;
        } else if (piece.canRotate && shelfY + pw <= board.height && ph <= board.width) {
          shelves.push({ y: shelfY, height: pw, x: ph, wastedHeight: 0 });
          placements.push({
            pieceId: piece.id,
            label: piece.label,
            x: 0,
            y: shelfY,
            width: ph,
            height: pw,
            rotated: true,
          });
          placed = true;
        }
      }

      if (!placed) {
        notPlaced.push(piece);
      }
    }

    if (placements.length > 0) {
      results.push({ boardIndex: boardIdx++, board, placements });
    }
    remaining = notPlaced;
  }

  return results;
}

// ============================================
// 3. Guillotine — Best Area Fit
// ============================================
interface FreeRect {
  x: number;
  y: number;
  width: number;
  height: number;
}

function solveGuillotine(board: Board, pieces: Piece[]): PlacedBoard[] {
  const all = expandPieces(pieces);
  all.sort((a, b) => (b.width * b.height) - (a.width * a.height));

  const results: PlacedBoard[] = [];
  let remaining = [...all];
  let boardIdx = 0;

  while (remaining.length > 0) {
    const placements: Placement[] = [];
    let freeRects: FreeRect[] = [{ x: 0, y: 0, width: board.width, height: board.height }];
    const notPlaced: Piece[] = [];

    for (const piece of remaining) {
      let bestRect = -1;
      let bestAreaDiff = Infinity;
      let useRotated = false;

      for (let i = 0; i < freeRects.length; i++) {
        const r = freeRects[i];
        const rArea = r.width * r.height;
        const pArea = piece.width * piece.height;

        // Normal fit
        if (piece.width <= r.width && piece.height <= r.height) {
          const diff = rArea - pArea;
          if (diff < bestAreaDiff) {
            bestAreaDiff = diff;
            bestRect = i;
            useRotated = false;
          }
        }
        // Rotated fit
        if (piece.canRotate && piece.height <= r.width && piece.width <= r.height) {
          const diff = rArea - pArea;
          if (diff < bestAreaDiff) {
            bestAreaDiff = diff;
            bestRect = i;
            useRotated = true;
          }
        }
      }

      if (bestRect >= 0) {
        const r = freeRects[bestRect];
        const pw = useRotated ? piece.height : piece.width;
        const ph = useRotated ? piece.width : piece.height;

        placements.push({
          pieceId: piece.id,
          label: piece.label,
          x: r.x,
          y: r.y,
          width: pw,
          height: ph,
          rotated: useRotated,
        });

        // Guillotine split: spargem dreptunghiul liber în două
        const newRects: FreeRect[] = [];

        // Dreptunghiul din dreapta piesei
        if (r.width - pw > 0) {
          newRects.push({
            x: r.x + pw,
            y: r.y,
            width: r.width - pw,
            height: ph, // doar înălțimea piesei
          });
        }
        // Dreptunghiul de sub piesă (pe toată lățimea dreptunghiului original)
        if (r.height - ph > 0) {
          newRects.push({
            x: r.x,
            y: r.y + ph,
            width: r.width,
            height: r.height - ph,
          });
        }

        freeRects.splice(bestRect, 1, ...newRects);
      } else {
        notPlaced.push(piece);
      }
    }

    if (placements.length > 0) {
      results.push({ boardIndex: boardIdx++, board, placements });
    }
    remaining = notPlaced;
  }

  return results;
}

// ============================================
// Dispatcher — rulează algoritmul selectat
// ============================================
export function runOptimization(
  algorithm: AlgorithmName,
  board: Board,
  pieces: Piece[]
): OptimizationResult {
  const start = performance.now();

  let boards: PlacedBoard[];
  let algoLabel: string;

  switch (algorithm) {
    case 'ffdh':
      boards = solveFFDH(board, pieces);
      algoLabel = 'First Fit Decreasing Height';
      break;
    case 'shelf':
      boards = solveShelfBestFit(board, pieces);
      algoLabel = 'Shelf Best Fit';
      break;
    case 'guillotine':
      boards = solveGuillotine(board, pieces);
      algoLabel = 'Guillotine Best Area';
      break;
    default:
      throw new Error(`Unknown algorithm: ${algorithm}`);
  }

  const elapsed = performance.now() - start;

  // Calculăm metrici
  const totalBoardArea = boards.reduce((sum, b) => sum + b.board.width * b.board.height, 0);
  const totalPieceArea = boards.reduce(
    (sum, b) => sum + b.placements.reduce((s, p) => s + p.width * p.height, 0),
    0
  );
  const utilization = totalBoardArea > 0 ? (totalPieceArea / totalBoardArea) * 100 : 0;

  return {
    algorithm: algoLabel,
    boards,
    metrics: {
      utilizationPercent: Math.round(utilization * 100) / 100,
      wastePercent: Math.round((100 - utilization) * 100) / 100,
      wasteArea: totalBoardArea - totalPieceArea,
      boardsUsed: boards.length,
      computeTimeMs: Math.round(elapsed * 100) / 100,
    },
  };
}
