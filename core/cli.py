from __future__ import annotations
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime

import click

from .checks import ping as do_ping, traceroute as do_trace, dns_lookup as do_dns, http_check as do_http
from .report import to_json, to_csv, to_jsonl
from . import __version__


CONTEXT_SETTINGS = dict(help_option_names=["-h", "--help"])


@click.group(context_settings=CONTEXT_SETTINGS)
@click.version_option(__version__, prog_name="NetProbe CLI")
@click.option("--verbose/--quiet", default=False, help="Mostra detalhes de saída.")
@click.option("--out-dir", type=click.Path(file_okay=False, path_type=Path),
              help="Diretório padrão para salvar relatórios quando --out não for fornecido.")
@click.option("--stamp/--no-stamp", default=False,
              help="Acrescenta timestamp (yyyyMMdd-HHmmss) ao nome do arquivo quando usando --out-dir.")
@click.pass_context
def main(ctx: click.Context, verbose: bool, out_dir: Optional[Path], stamp: bool):
    """NetProbe CLI – Diagnósticos de rede rápidos e exportáveis."""
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    ctx.obj["out_dir"] = out_dir
    ctx.obj["stamp"] = stamp


# -------------------- PING --------------------
@main.command()
@click.argument("host")
@click.option("-c", "count", default=4, show_default=True, help="Número de pacotes.")
@click.option("-t", "timeout", default=3, show_default=True, help="Timeout (s) por pacote.")
@click.option("--out", type=click.Path(dir_okay=False, path_type=Path), help="Arquivo de saída.")
@click.option("--format", "fmt", type=click.Choice(["json", "jsonl", "csv"]), help="Formato de saída.")
@click.pass_context
def ping(ctx: click.Context, host: str, count: int, timeout: int, out: Optional[Path], fmt: Optional[str]):
    """Executa ping em HOST."""
    res = do_ping(host, count=count, timeout=timeout)
    out = _resolve_out(ctx, out, default_stem=f"ping_{_slug(host)}", fmt=fmt)
    _maybe_export([res], out, fmt)
    _echo_result(ctx, res)


# -------------------- TRACEROUTE --------------------
@main.command(name="trace")
@click.argument("host")
@click.option("-m", "max_hops", default=30, show_default=True, help="Máximo de saltos.")
@click.option("-t", "timeout", default=3, show_default=True, help="Timeout (s) por salto.")
@click.option("--out", type=click.Path(dir_okay=False, path_type=Path), help="Arquivo de saída.")
@click.option("--format", "fmt", type=click.Choice(["json", "jsonl", "csv"]), help="Formato de saída.")
@click.pass_context
def trace(ctx: click.Context, host: str, max_hops: int, timeout: int, out: Optional[Path], fmt: Optional[str]):
    """Executa traceroute/tracert até HOST."""
    res = do_trace(host, max_hops=max_hops, timeout=timeout)
    out = _resolve_out(ctx, out, default_stem=f"trace_{_slug(host)}", fmt=fmt)
    _maybe_export([res], out, fmt)
    _echo_result(ctx, res)


# -------------------- DNS --------------------
@main.command()
@click.argument("name")
@click.option("--family", type=click.Choice(["ipv4", "ipv6", "both"]), default="both", show_default=True,
              help="Família de endereços a resolver.")
@click.option("--out", type=click.Path(dir_okay=False, path_type=Path), help="Arquivo de saída.")
@click.option("--format", "fmt", type=click.Choice(["json", "jsonl", "csv"]), help="Formato de saída.")
@click.pass_context
def dns(ctx: click.Context, name: str, family: str, out: Optional[Path], fmt: Optional[str]):
    """Resolve DNS para NAME."""
    res = do_dns(name, family=family)
    out = _resolve_out(ctx, out, default_stem=f"dns_{_slug(name)}", fmt=fmt)
    _maybe_export([res], out, fmt)
    _echo_result(ctx, res)


# -------------------- HTTP --------------------
@main.command()
@click.argument("url")
@click.option("-t", "timeout", default=5, show_default=True, help="Timeout (s).")
@click.option("-X", "method", default="GET", show_default=True, help="Método HTTP (GET, HEAD, ...)")
@click.option("--expect", "expect_codes", type=int, multiple=True,
              help="Códigos HTTP esperados. Use múltiplas vezes: --expect 200 --expect 301")
@click.option("--out", type=click.Path(dir_okay=False, path_type=Path), help="Arquivo de saída.")
@click.option("--format", "fmt", type=click.Choice(["json", "jsonl", "csv"]), help="Formato de saída.")
@click.pass_context
def http(ctx: click.Context, url: str, timeout: int, method: str,
         expect_codes: List[int], out: Optional[Path], fmt: Optional[str]):
    """Verifica URL HTTP/HTTPS."""
    res = do_http(url, timeout=timeout, method=method)
    if expect_codes:
        res["meets_expectation"] = bool(res.get("status_code") in set(expect_codes))
        res["expected"] = list(sorted(set(expect_codes)))
    out = _resolve_out(ctx, out, default_stem=f"http_{_slug(url)}", fmt=fmt)
    _maybe_export([res], out, fmt)
    _echo_result(ctx, res)


# -------------------- RUN (tudo em uma passada) --------------------
@main.command()
@click.argument("host")
@click.option("--http", "http_url", help="URL para checagem HTTP adicional.")
@click.option("--family", type=click.Choice(["ipv4", "ipv6", "both"]), default="both", show_default=True,
              help="Família de DNS (para --host).")
@click.option("--http-expect", "http_expect", type=int, multiple=True,
              help="(Somente com --http) códigos HTTP esperados. Ex.: --http-expect 200 --http-expect 301")
@click.option("--out", type=click.Path(dir_okay=False, path_type=Path), required=False, help="Arquivo de saída.")
@click.option("--format", "fmt", type=click.Choice(["json", "jsonl", "csv"]), required=False, help="Formato de saída.")
@click.pass_context
def run(ctx: click.Context, host: str, http_url: Optional[str], family: str,
        http_expect: List[int], out: Optional[Path], fmt: Optional[str]):
    """Executa PING, TRACE, DNS e opcionalmente HTTP em uma única execução."""
    results: List[Dict[str, Any]] = []
    results.append(do_ping(host))
    results.append(do_trace(host))
    results.append(do_dns(host, family=family))
    if http_url:
        http_res = do_http(http_url)
        if http_expect:
            http_res["meets_expectation"] = bool(http_res.get("status_code") in set(http_expect))
            http_res["expected"] = list(sorted(set(http_expect)))
        results.append(http_res)

    out = _resolve_out(ctx, out, default_stem=f"run_{_slug(host)}", fmt=fmt)
    _maybe_export(results, out, fmt)
    for r in results:
        _echo_result(ctx, r)


# -------------------- helpers --------------------
def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def _slug(s: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in s).strip("_")


def _resolve_out(ctx: click.Context, out: Optional[Path], default_stem: str, fmt: Optional[str]) -> Optional[Path]:
    """Resolve um caminho de saída quando só --out-dir foi fornecido (ou nada)."""
    if out:
        return out
    out_dir: Optional[Path] = ctx.obj.get("out_dir")
    if not out_dir or not fmt:
        return None
    stamp: bool = ctx.obj.get("stamp", False)
    stem = f"{default_stem}_{_timestamp()}" if stamp else default_stem
    ext = ".jsonl" if fmt == "jsonl" else (".json" if fmt == "json" else ".csv")
    return out_dir / f"{stem}{ext}"


def _maybe_export(data: List[Dict[str, Any]], out: Optional[Path], fmt: Optional[str]) -> None:
    if not out or not fmt:
        return
    if fmt == "json":
        p = to_json(data, out)
        click.echo(f"\n[✓] Relatório JSON salvo em: {p}")
    elif fmt == "jsonl":
        p = to_jsonl(data, out)
        click.echo(f"\n[✓] Relatório JSONL salvo em: {p}")
    elif fmt == "csv":
        paths = to_csv(data, out)
        if paths:
            click.echo("\n[✓] CSV salvo em:")
            for p in paths:
                click.echo(f"  - {p}")
        else:
            click.echo("\n[!] Nada para salvar em CSV.")


def _echo_result(ctx: click.Context, res: Dict[str, Any]) -> None:
    verbose: bool = ctx.obj.get("verbose", False)
    t = res.get("type", "result")
    ok = res.get("ok", False)
    prefix = "[OK]" if ok else "[X]"
    click.echo(f"{prefix} {t.upper()}")

    if t == "ping" and verbose:
        click.echo(res.get("stdout", "").strip())
    elif t == "traceroute" and verbose:
        click.echo(res.get("stdout", "").strip())
    elif t == "dns":
        addrs = ", ".join(res.get("addresses", [])) or "(nenhum)"
        click.echo(f"  • Host: {res.get('name')}\n  • Endereços: {addrs}")
        if verbose and res.get("errors"):
            click.echo(f"  • Erros: {res['errors']}")
    elif t == "http":
        if ok:
            line = f"  • {res.get('method')} {res.get('url')} → {res.get('status_code')} ({res.get('elapsed_ms')} ms)"
            if res.get("meets_expectation") is not None:
                line += f"  | esperado: {res.get('expected')} → {'OK' if res.get('meets_expectation') else 'FALHOU'}"
            click.echo(line)
            click.echo(f"  • Final: {res.get('final_url')}")
        else:
            click.echo(f"  • Falha: {res.get('error')}")

    if verbose and res.get("stderr"):
        click.echo("\n[stderr]\n" + res["stderr"])

    if verbose and not any(k in res for k in ("stdout", "stderr")):
        import json as _json
        click.echo("\n" + _json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())