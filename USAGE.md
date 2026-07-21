# EmailRecon v2.0 - Usage Guide

This document explains how to use the EmailRecon tool and its available command-line options.

---

## Basic Syntax

```bash
python3 email-recon.py -u <TARGET_URL> [OPTIONS]
```

Example:

```bash
python3 email-recon.py -u https://example.com
```

---

## Command-Line Options

| Option | Description |
|--------|-------------|
| `-u`, `--url` | Target website URL (Required) |
| `-o`, `--output` | Save results to a custom output file |
| `--no-save` | Do not automatically save scan results |
| `--headers` | Display the target website's HTTP response headers |
| `-m`, `--max-pages` | Maximum number of pages to crawl (Default: 100) |
| `-d`, `--delay` | Delay between HTTP requests in seconds |
| `-t`, `--timeout` | HTTP request timeout in seconds (Default: 10) |
| `--ignore-robots` | Ignore robots.txt restrictions |
| `--same-domain` | Crawl only links from the target domain |
| `--max-host-failures` | Skip a host after a specified number of consecutive failures |
| `--show-errors` | Display detailed request and connection errors |
| `-q`, `--quiet` | Quiet mode (display only the final results) |

---

# Examples

### Basic Website Scan

```bash
python3 email-recon.py -u https://example.com
```

---

### Display HTTP Headers

```bash
python3 email-recon.py -u https://example.com --headers
```

---

### Scan Only the Same Domain

```bash
python3 email-recon.py -u https://example.com --same-domain
```

---

### Limit the Crawl to 50 Pages

```bash
python3 email-recon.py -u https://example.com -m 50
```

---

### Add a 2-Second Delay Between Requests

```bash
python3 email-recon.py -u https://example.com -d 2
```

---

### Set a Custom Timeout

```bash
python3 email-recon.py -u https://example.com -t 20
```

---

### Save Results to a Custom File

```bash
python3 email-recon.py -u https://example.com -o emails.txt
```

---

### Ignore robots.txt

```bash
python3 email-recon.py -u https://example.com --ignore-robots
```

---

### Show Connection Errors

```bash
python3 email-recon.py -u https://example.com --show-errors
```

---

### Quiet Mode

```bash
python3 email-recon.py -u https://example.com -q
```

---

## Notes

- Always include the `-u` or `--url` option to specify the target website.
- The tool automatically saves results unless the `--no-save` option is used.
- Only use this tool on systems that you own or have explicit permission to test.

---

## Disclaimer

This tool is intended for educational purposes and authorized security testing only. The developer is not responsible for any misuse of this software.
