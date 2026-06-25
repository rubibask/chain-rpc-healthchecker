"""Chain RPC Health Checker — Monitor EVM RPC endpoint health."""

import json
import os
import statistics
import time
from datetime import datetime, timezone, timedelta

import click
import requests
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.live import Live
from web3 import Web3

WIB = timezone(timedelta(hours=7))


def check_endpoint(rpc_url, timeout=10):
    """Check health of a single RPC endpoint."""
    result = {
        "rpc": rpc_url,
        "status": "DOWN",
        "latency_ms": None,
        "block_number": None,
        "chain_id": None,
        "peer_count": None,
        "syncing": None,
        "error": None,
    }

    try:
        w3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": timeout}))
        if not w3.is_connected():
            result["error"] = "Connection failed"
            return result

        # Measure latency with eth_blockNumber
        start = time.time()
        block = w3.eth.block_number
        latency = (time.time() - start) * 1000

        result["status"] = "OK"
        result["latency_ms"] = round(latency, 1)
        result["block_number"] = block

        # Get chain ID
        try:
            result["chain_id"] = w3.eth.chain_id
        except Exception:
            pass

        # Check syncing
        try:
            syncing = w3.eth.syncing
            result["syncing"] = syncing if syncing else False
        except Exception:
            pass

        # Get peer count
        try:
            result["peer_count"] = w3.net.peer_count
        except Exception:
            pass

        # Mark as slow if latency > 2s
        if latency > 2000:
            result["status"] = "SLOW"

    except Exception as e:
        result["error"] = str(e)[:200]

    return result


def benchmark_endpoint(rpc_url, count=100, timeout=10):
    """Benchmark an RPC endpoint with multiple requests."""
    latencies = []
    errors = 0

    w3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": timeout}))
    if not w3.is_connected():
        return {"error": "Cannot connect", "count": count, "success": 0, "failed": count}

    for i in range(count):
        try:
            start = time.time()
            w3.eth.block_number
            latencies.append((time.time() - start) * 1000)
        except Exception:
            errors += 1

    if not latencies:
        return {"error": "All requests failed", "count": count, "success": 0, "failed": count}

    return {
        "count": count,
        "success": len(latencies),
        "failed": errors,
        "avg_ms": round(statistics.mean(latencies), 1),
        "median_ms": round(statistics.median(latencies), 1),
        "min_ms": round(min(latencies), 1),
        "max_ms": round(max(latencies), 1),
        "p95_ms": round(sorted(latencies)[int(len(latencies) * 0.95)], 1) if len(latencies) >= 20 else None,
        "p99_ms": round(sorted(latencies)[int(len(latencies) * 0.99)], 1) if len(latencies) >= 100 else None,
    }


def load_config(config_path):
    """Load endpoints from config file."""
    with open(config_path) as f:
        return json.load(f)


def format_block(num):
    """Format block number for display."""
    if num is None:
        return "—"
    if num >= 1e6:
        return f"{num/1e6:.1f}M"
    if num >= 1e3:
        return f"{num/1e3:.1f}K"
    return str(num)


def render_health_table(results):
    """Render health check results as a table."""
    console = Console()
    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Endpoint", max_width=25)
    table.add_column("Chain", max_width=8)
    table.add_column("Status", justify="center")
    table.add_column("Latency", justify="right")
    table.add_column("Block", justify="right")
    table.add_column("Peers", justify="right")

    for r in results:
        status_style = {"OK": "green", "SLOW": "yellow", "DOWN": "red"}.get(r.get("status"), "dim")
        status_str = f"[{status_style}]{r.get('status', '?')}[/{status_style}]"
        latency_str = f"{r['latency_ms']}ms" if r.get("latency_ms") else "—"

        table.add_row(
            r.get("name", r.get("rpc", "?"))[:25],
            r.get("chain", "?"),
            status_str,
            latency_str,
            format_block(r.get("block_number")),
            str(r.get("peer_count", "—")),
        )

    now = datetime.now(WIB).strftime("%Y-%m-%d %H:%M WIB")
    panel = Panel(table, title="[bold]RPC Health Check[/bold]", subtitle=f"Updated: {now}")
    console.print(panel)


def render_benchmark_table(name, result):
    """Render benchmark results."""
    console = Console()
    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Metric", style="dim")
    table.add_column("Value", justify="right")

    table.add_row("Endpoint", name)
    table.add_row("Requests", str(result["count"]))
    table.add_row("Success", f"[green]{result['success']}[/green]")
    table.add_row("Failed", f"[red]{result['failed']}[/red]")
    table.add_row("Avg Latency", f"{result.get('avg_ms', '—')}ms")
    table.add_row("Median (p50)", f"{result.get('median_ms', '—')}ms")
    table.add_row("Min", f"{result.get('min_ms', '—')}ms")
    table.add_row("Max", f"{result.get('max_ms', '—')}ms")
    if result.get("p95_ms"):
        table.add_row("p95", f"{result['p95_ms']}ms")
    if result.get("p99_ms"):
        table.add_row("p99", f"{result['p99_ms']}ms")

    console.print(Panel(table, title="[bold]Benchmark Results[/bold]"))


@click.command()
@click.option("--config", "-c", "config_file", default=None, help="Endpoints config JSON file")
@click.option("--rpc", default=None, help="Single RPC endpoint URL")
@click.option("--watch", "-w", is_flag=True, help="Continuous monitoring mode")
@click.option("--interval", default=30, help="Refresh interval in seconds")
@click.option("--benchmark", is_flag=True, help="Benchmark mode")
@click.option("--count", default=100, help="Number of requests for benchmark")
@click.option("--output", "-o", default=None, help="Export results to JSON")
@click.option("--timeout", default=10, help="Request timeout in seconds")
def main(config_file, rpc, watch, interval, benchmark, count, output, timeout):
    """Monitor EVM RPC endpoint health and performance."""
    console = Console()

    def run_check():
        results = []

        if config_file:
            config = load_config(config_file)
            endpoints = config.get("endpoints", [])
            for ep in endpoints:
                result = check_endpoint(ep["rpc"], timeout)
                result["name"] = ep.get("name", ep["rpc"])
                result["chain"] = ep.get("chain", "?")
                results.append(result)
        elif rpc:
            result = check_endpoint(rpc, timeout)
            result["name"] = rpc
            result["chain"] = "?"
            results.append(result)
        else:
            console.print("[red]Error: Provide --config or --rpc[/red]")
            return []

        render_health_table(results)

        if output:
            with open(output, "w") as f:
                json.dump(results, f, indent=2, default=str)
            console.print(f"\n[green]Results saved to {output}[/green]")

        return results

    def run_benchmark():
        if rpc:
            result = benchmark_endpoint(rpc, count, timeout)
            render_benchmark_table(rpc, result)
        elif config_file:
            config = load_config(config_file)
            for ep in config.get("endpoints", []):
                result = benchmark_endpoint(ep["rpc"], count, timeout)
                render_benchmark_table(ep.get("name", ep["rpc"]), result)
                console.print()

    if benchmark:
        run_benchmark()
    elif watch:
        try:
            while True:
                console.clear()
                run_check()
                console.print(f"\n[dim]Refreshing every {interval}s... (Ctrl+C to exit)[/dim]")
                time.sleep(interval)
        except KeyboardInterrupt:
            console.print("\nExiting...")
    else:
        run_check()


if __name__ == "__main__":
    main()
