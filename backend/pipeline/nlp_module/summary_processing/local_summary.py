import sys
from pipeline.nlp_module.dataframe_processing.chunk_parse import load_chunk_dataframe
from .findings import build_findings


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    df = load_chunk_dataframe(args[0]) if args else load_chunk_dataframe()
    findings = build_findings(df)
    for f in findings:
        print(f["label"], f["n_chunks"], f["chunks"], len(f["stated_links"]))

    if "--summarise" in sys.argv:
        from .summarise import add_summaries
        top = findings[:3]
        print(add_summaries(top))
        for f in top:
            print(f["label"], "->", f.get("summary"))


if __name__ == "__main__":
    main()