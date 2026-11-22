# How to start brief B11 (on a laptop that is not the team Mac)

You need: git, Python 3.11 or newer, Claude Code, and push access to github.com/PROSTLE/cdawn.

1. Get the branch and set up (about 5 minutes):
   ```bash
   git clone https://github.com/PROSTLE/cdawn.git      # or, in an existing clone: git fetch origin
   cd cdawn
   git checkout b11-params
   python3 -m venv .venv
   source .venv/bin/activate          # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Quick check that the driver runs (about 3–5 minutes):
   ```bash
   python eval_results/b11_params_20261121/fly_param.py . A1_base_50_20_20 runs/b11_check 2
   ```
   It should print `A1_base_50_20_20_s2 done sep_viol=0 ...`.
3. Start Claude Code in the `cdawn` folder, in auto mode, and paste:
   > Do brief B11: read `docs/briefs/B11_evaluator_parameters_live.md` and follow it to the end without asking me
   > anything. Work on branch `b11-params` and push to it as the brief says.
4. Leave the laptop plugged in and awake. It runs until Tue 2026-11-24 evening and pushes as it goes. At the end it
   prints the branch name and a short note for B05.
