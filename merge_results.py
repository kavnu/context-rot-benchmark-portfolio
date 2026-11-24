"""merge_results.py - ONLY needed if teammates ran different phases on their own computers / keys.
   Each person sends their results/results.csv; put them in results/parts/ (any file names), then:
     python merge_results.py                 -> results/merged_results.csv
     python report.py results/merged_results.csv > results/report.md
   The merged file is kept apart from results/results.csv on purpose, so your own budget guard is not confused
   by money other people spent. Duplicate answers (same experiment, question, repetition) keep the first copy."""
import glob, sys
import pandas as pd

parts = sorted(glob.glob("results/parts/*.csv"))
if not parts:
    sys.exit("put the teammates' results.csv files into results/parts/ first")
df = pd.concat([pd.read_csv(p).assign(source_file=p) for p in parts], ignore_index=True)
before = len(df)
df = df.drop_duplicates(["exp_id", "qid", "rep"], keep="first")
df.to_csv("results/merged_results.csv", index=False)
print(f"{len(parts)} files, {before} rows, {before - len(df)} duplicates dropped -> results/merged_results.csv ({len(df)} rows)")
print(df.groupby("source_file").exp_id.nunique().rename("experiments per file").to_string())
