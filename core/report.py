from __future__ import annotations
import csv
import json
from pathlib import Path
from typing import Dict, Any, List


def to_json(data: List[Dict[str, Any]], out: Path) -> Path:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def to_jsonl(data: List[Dict[str, Any]], out: Path) -> Path:
    """Grava JSON Lines (um objeto JSON por linha)."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for item in data:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    return out


def to_csv(data: List[Dict[str, Any]], out: Path) -> List[Path]:
    """Gera um CSV por tipo de checagem (ping/traceroute/dns/http). Retorna a lista de caminhos."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)

    by_type: Dict[str, List[Dict[str, Any]]] = {}
    for item in data:
        by_type.setdefault(item.get("type", "unknown"), []).append(item)

    paths: List[Path] = []
    for t, items in by_type.items():
        # Se o nome terminar em .csv e houver só um tipo, usa exatamente esse nome.
        # Caso contrário, gera <nome>_<tipo>.csv
        p = out if out.suffix.lower() == ".csv" and len(by_type) == 1 else out.with_name(
            f"{out.stem}_{t}{out.suffix or '.csv'}"
        )

        rows = [flatten_dict(i) for i in items]
        if rows:
            fieldnames = sorted({k for r in rows for k in r.keys()})
            with p.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=fieldnames)
                w.writeheader()
                w.writerows(rows)
            paths.append(p)
    return paths


def flatten_dict(d: Dict[str, Any], parent_key: str = "", sep: str = ".") -> Dict[str, Any]:
    """Achatamento recursivo para facilitar exportação CSV (listas viram strings separadas por vírgula)."""
    items: List[tuple[str, Any]] = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        elif isinstance(v, list):
            items.append((new_key, ",".join(map(str, v))))
        else:
            items.append((new_key, v))
    return dict(items)