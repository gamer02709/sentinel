# Board Cutting Optimizer - team SENTINEL

A web application that minimizes material waste when cutting furniture parts from large flat boards (MDF, PAL, or similar), using 2D optimization algorithms.

## Problem

A furniture manufacturer buys large raw boards (e.g. 2800 x 2070 mm) and must cut many smaller parts out of them (cabinet sides, doors, shelves). Poor placement wastes material and increases cost. This project finds layouts that use as few boards as possible and leave as little waste as possible (the 2D bin packing / cutting stock problem).

## What the application does

1. **Input:** the user enters the available boards (size, quantity, cost per m²) and the parts to cut (size, quantity, whether rotation is allowed). Optionally, the saw kerf width.
2. **Optimization:** the backend computes a placement for every part, respecting two constraints:
   - parts must fit entirely inside the board;
   - parts must not overlap.
3. **Visualization:** each board is drawn to scale with its parts placed on it.
4. **Metrics:** for each board and in total:
   - surface utilization (%)
   - leftover material / waste (m²)
   - number of boards used
   - total material cost
   - execution time
5. **Algorithm comparison:** several algorithms run on the same input and are compared by utilization, boards used, waste, and runtime.
