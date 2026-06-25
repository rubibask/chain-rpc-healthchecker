# Chain RPC Health Checker

Monitor health and latency of EVM RPC endpoints. Track uptime, detect failures, benchmark performance, and get alerts when endpoints go down.

## Features

- Health check for multiple RPC endpoints simultaneously
- Latency measurement (avg, p50, p95, p99)
- Block height monitoring and sync detection
- Uptime tracking with history
- Alert via webhook (Slack, Discord, Telegram)
- Dashboard mode with live updates
- JSON/CSV report export

## Supported Chains

Any EVM chain with JSON-RPC endpoint:
- Ethereum, Base, Arbitrum, Optimism, Polygon, BSC
- Custom endpoints (self-hosted nodes, private RPCs)

## Installation

```bash
git clone https://github.com/rubibask/chain-rpc-healthchecker.git
cd chain-rpc-healthchecker
pip install -r requirements.txt
```

## Quick Start

```bash
# Check all endpoints in config
python healthcheck.py --config endpoints.json

# Single endpoint check
python healthcheck.py --rpc https://eth.llamarpc.com

# Continuous monitoring (every 30s)
python healthcheck.py --config endpoints.json --watch --interval 30

# Benchmark mode (100 requests)
python healthcheck.py --rpc https://eth.llamarpc.com --benchmark --count 100

# Export report
python healthcheck.py --config endpoints.json --output report.json
```

## Configuration

`endpoints.json`:
```json
{
  "endpoints": [
    {
      "name": "Ethereum — Public Node",
      "chain": "ethereum",
      "rpc": "https://ethereum.publicnode.com",
      "expected_chain_id": 1
    },
    {
      "name": "Ethereum — LlamaRPC",
      "chain": "ethereum",
      "rpc": "https://eth.llamarpc.com",
      "expected_chain_id": 1
    },
    {
      "name": "Base — Official",
      "chain": "base",
      "rpc": "https://mainnet.base.org",
      "expected_chain_id": 8453
    },
    {
      "name": "Arbitrum — Official",
      "chain": "arbitrum",
      "rpc": "https://arb1.arbitrum.io/rpc",
      "expected_chain_id": 42161
    }
  ],
  "alerts": {
    "webhook_url": "https://hooks.slack.com/...",
    "alert_on_failure": true,
    "alert_on_high_latency": true,
    "latency_threshold_ms": 2000
  }
}
```

## Output Example

```
╔═══════════════════════════════════════════════════════════════════════════════╗
║                        RPC HEALTH CHECK REPORT                                ║
║                        2025-01-15 14:30 WIB                                   ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║ Endpoint              │ Chain    │ Status │ Latency │ Block    │ Peers       ║
╠═══════════════════════╪══════════╪════════╪═════════╪══════════╪═════════════╣
║ Ethereum Public Node  │ ETH      │ ✅ OK   │ 124ms   │ 19.2M    │ 42          ║
║ Ethereum LlamaRPC     │ ETH      │ ✅ OK   │ 89ms    │ 19.2M    │ 38          ║
║ Base Official         │ BASE     │ ✅ OK   │ 67ms    │ 7.1M     │ —           ║
║ Arbitrum Official     │ ARB      │ ⚠️ Slow │ 2.1s    │ 180.5M   │ 25          ║
╚═══════════════════════════════════════════════════════════════════════════════╝
```

## Commands

| Mode | Description |
|------|-------------|
| `--check` | One-time health check (default) |
| `--watch` | Continuous monitoring |
| `--benchmark` | Performance benchmark (N requests) |
| `--compare` | Compare endpoints side by side |

## Requirements

- Python 3.9+
- web3>=6.0
- requests
- rich
- click

## License

MIT
