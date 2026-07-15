import json
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]


def main():
    try:
        import streamlit as st
    except Exception:
        print("Streamlit is not installed.")
        return

    state_path = BASE_DIR / "journal" / "state.json"
    if not state_path.exists():
        st.warning("No runtime state found. Run `python run.py` first.")
        return

    state = json.loads(state_path.read_text(encoding="utf-8"))
    st.set_page_config(page_title="A-Share Trading OS", layout="wide")
    st.title("A-Share Trading OS")
    st.caption("Simulated by default. No broker order unless explicitly implemented and reviewed.")

    meta = state.get("meta", {})
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Version", meta.get("version", "prod"))
    c2.metric("Data Health", meta.get("data_health", {}).get("status", "UNKNOWN"))
    c3.metric("Actions", ", ".join(sorted({row["decision"]["action"] for row in state.get("results", [])})))
    c4.metric("Exposure", f"{meta.get('exposure', 0) * 100:.2f}%")
    st.caption(f"Source: {meta.get('data_source', 'unknown')} | Mode: {meta.get('mode', 'simulated')}")
    if meta.get("errors"):
        with st.expander("Data Warnings"):
            st.json(meta.get("errors"))

    rows = []
    for row in state.get("results", []):
        rows.append(
            {
                "code": row["position"]["code"],
                "name": row["position"]["name"],
                "price": row["price"],
                "workspace_trend": row["workspace"]["research"]["trend"],
                "quant_alpha": row["quant"]["alpha"],
                "decision": row["decision"]["action"],
                "score": row["decision"]["score"],
                "execution": row["execution"]["status"],
                "shares": row["execution"]["shares"],
            }
        )
    st.dataframe(pd.DataFrame(rows), use_container_width=True)


if __name__ == "__main__":
    main()
