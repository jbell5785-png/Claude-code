Logs of the two weight-tuning runs. Commands:

    python3 analysis/tune.py competent   14 600 7
    python3 analysis/tune.py competitive  9 700 11 focus=.15 focusMon=.34 mval=14 mret=.36 farmGrow=3.9 farmRisk=.45

Both were stopped once the weights had settled (competent after generation 6, competitive after generation 4).
The last line of each log, rounded, is what engine/competent.inc and engine/competitive.inc contain. Tuning used
noise 0 and no lookahead. The lookahead settings (topK 8, samples 4, depth 2) were chosen afterwards by win share
against two copies without lookahead. The weights are fixed inputs to every experiment.
