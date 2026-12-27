#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Yu Peng
"""
Data integration for the BO-electrocatalyst skill.

Loads historical experiment data from multiple sources and unifies them into
the CSV schema consumed by bo_pipeline.py. Sources (Garnett on "data" D=(x,y)):

  1. Local CSV  (assets/experiment_template.csv)
  2. WorkBuddy task history / workspace memory logs  (.workbuddy/memory/*.md)
  3. Notion experiment logs   (via MCP notion-search / notion-fetch at runtime)
  4. ima knowledge base       (catalyst literature / material databases)

The Notion / ima connectors are MCP tools handled by the WorkBuddy agent at
runtime; this script provides the parsing helpers so those retrieved texts can
be normalized into the standard schema below.

Standard schema columns (extend as needed):
  sample_id, T_C, t_h, pH, E_V, m_cat, x_M1, x_M2, eta_10mA, tafel,
  mass_activity, FE, ECSA, stability_100h_loss, cost, block
"""
from __future__ import annotations
import re, csv
from contextlib import nullcontext
from pathlib import Path
from typing import Iterable
import pandas as pd


SCHEMA = [
    "sample_id", "T_C", "t_h", "pH", "E_V", "m_cat",
    "x_M1", "x_M2", "eta_10mA", "tafel",
    "mass_activity", "FE", "ECSA", "stability_100h_loss", "cost", "block",
]


def from_csv(path: str, text_columns=()) -> pd.DataFrame:
    """Check the original header and row widths before pandas can rename or shift data."""
    source = nullcontext(path) if hasattr(path, "read") else open(path, newline="", encoding="utf-8-sig")
    with source as stream:
        start = stream.tell()
        rows = csv.reader(stream, strict=True)
        try:
            header = [value.strip() for value in next(rows, [])]
            if not header or not all(header) or len(set(header)) != len(header):
                raise ValueError("Missing or duplicate CSV column names")
            for row in rows:
                if row and len(row) != len(header):
                    raise ValueError(f"Unexpected CSV field count at line {rows.line_num}")
        except csv.Error as exc:
            raise ValueError(f"Malformed CSV at line {rows.line_num}") from exc
        stream.seek(start)
        types = {name: str for name in ("sample_id", *text_columns)}
        return pd.read_csv(stream, header=0, names=header, dtype=types, keep_default_na=False)


def from_workbuddy_memory(memory_dir: str) -> pd.DataFrame:
    """Parse rows embedded in .workbuddy/memory/*.md daily logs.

    Convention: logs may contain fenced ```bo-table blocks with TSV rows.
    """
    rows = []
    for md in Path(memory_dir).glob("*.md"):
        text = md.read_text(encoding="utf-8")
        for block in re.findall(r"```bo-table\n(.*?)```", text, re.S):
            for line in block.strip().splitlines():
                if line.startswith("#") or not line.strip():
                    continue
                rows.append(line.split("\t"))
    if not rows:
        return pd.DataFrame(columns=SCHEMA)
    return pd.DataFrame(rows, columns=SCHEMA[: len(rows[0])])


def from_notion_text(markdown_pages: Iterable[str]) -> pd.DataFrame:
    """Normalize Notion page text (retrieved via MCP notion-fetch) into rows.

    Expects each page to contain a markdown table whose first column is
    sample_id. Returns a stacked DataFrame.
    """
    frames = []
    for txt in markdown_pages:
        # crude markdown table parser
        lines = [l for l in txt.splitlines() if l.strip().startswith("|")]
        if len(lines) < 2:
            continue
        header = [c.strip() for c in lines[0].strip("|").split("|")]
        data = [[c.strip() for c in l.strip("|").split("|")] for l in lines[2:]]
        frames.append(pd.DataFrame(data, columns=header))
    if not frames:
        return pd.DataFrame(columns=SCHEMA)
    return pd.concat(frames, ignore_index=True)


def merge_sources(*dfs: pd.DataFrame) -> pd.DataFrame:
    """Keep the most complete whole row for each ID, preferring earlier sources on ties."""
    df = pd.concat(dfs, ignore_index=True)
    if "sample_id" in df.columns:
        if df.sample_id.isna().any() or df.sample_id.astype(str).str.strip().eq("").any():
            raise ValueError("Cannot merge sources with missing sample_id")
        completeness = df.replace(r"^\s*$", pd.NA, regex=True).count(axis=1)
        best = completeness.groupby(df.sample_id, sort=False).idxmax()
        df = df.loc[best]
    return df.reset_index(drop=True)


def to_csv(df: pd.DataFrame, path: str) -> None:
    df.to_csv(path, index=False)


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "merged_experiments.csv"
    here = Path(__file__).resolve().parent.parent
    csv_df = from_csv(here / "assets" / "experiment_template.csv")
    merged = merge_sources(csv_df)
    to_csv(merged, out)
    print(f"merged {len(merged)} rows -> {out}")
