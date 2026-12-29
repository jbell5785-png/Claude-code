// Weights from analysis/tune.py (self-play, win-share objective), rounded.
a.focus = 0.07; a.focusMon = 0.17; a.mval = 16; a.mret = 0.2;
a.farmW = 1.08; a.farmGrow = 1.8; a.farmRisk = 0.56;
a.lambda = 0.63; a.leadMix = 0.55;   // opponents' expected points count against a move
a.joinC = 0.4; a.joinF = 0.42;       // anticipates mergers of contested cities and fields
a.count = 1;                         // tracks which tiles are still to come
a.topK = 8; a.samples = 4; a.depth = 2;  // plays out both opponents' replies on sampled draws
