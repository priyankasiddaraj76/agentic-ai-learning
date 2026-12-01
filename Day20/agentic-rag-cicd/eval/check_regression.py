import argparse, json, sys

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--current", required=True)
    p.add_argument("--baseline", required=True)
    p.add_argument("--thresholds", default="eval/thresholds.json")
    args = p.parse_args()
    current = json.load(open(args.current, encoding="utf-8"))
    baseline = json.load(open(args.baseline, encoding="utf-8"))
    thresholds = json.load(open(args.thresholds, encoding="utf-8"))
    if "note" in baseline:
        print("ERROR: eval/baseline.json is a bootstrap placeholder.")
        print("Run the CI subset, review its report, and copy the accepted report to eval/baseline.json.")
        sys.exit(2)
    failures = []
    # Gate every configured mode/metric against its accepted baseline.
    for mode, metric_limits in thresholds.items():
        for metric, tolerance in metric_limits.items():
            actual = current["modes"][mode]["metrics"][metric]
            expected = baseline["modes"][mode]["metrics"][metric]
            floor = expected - tolerance
            status = "PASS" if actual >= floor else "FAIL"
            print(f"{status}: {mode}.{metric}: current={actual:.4f}, "
                  f"baseline={expected:.4f}, allowed_drop={tolerance:.4f}")
            if actual < floor:
                failures.append(f"{mode}.{metric} regressed: {actual:.4f} < {floor:.4f}")
    if failures:
        print("\nRegression gate failed:")
        print("\n".join("- " + x for x in failures))
        sys.exit(1)
    print("\nRegression gate passed.")

if __name__ == "__main__":
    main()
