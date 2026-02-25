import sys
import json
from orats_client import ORATSClient

def main():
    ticker = sys.argv[1] if len(sys.argv) > 1 else "SPY"
    client = ORATSClient()
    
    ivr = client.get_iv_rank(ticker)
    summary = client.get_summary(ticker)
    core = client.get_core(ticker)
    
    print(f"--- ORATS Data for {ticker} ---")
    if ivr:
        print(f"IV: {ivr.iv:.2f}%")
        print(f"IV Rank (1Y): {ivr.iv_rank_1y:.1f}%")
        print(f"IV Percentile (1Y): {ivr.iv_pct_1y:.1f}%")
    else:
        print("IV Rank not available.")
        
    if summary:
        print(f"IV 30D: {summary.iv_30d:.2f}")
        print(f"Term Structure Slope (60-30): {summary.term_structure_slope:.4f}")
        print(f"Put Skew (30D): {summary.put_skew_30d:.4f}")
    else:
        print("Summary not available.")

    if core:
        print(f"HV (20D Realized): {core.or_hv_20d_pct:.2f}%")
        print(f"IV-HV Spread: {core.iv_hv_spread:.2f}%")
        print(f"Days to Earnings: {core.days_to_next_earnings}")
    else:
        print("Core data not available.")

if __name__ == "__main__":
    main()
