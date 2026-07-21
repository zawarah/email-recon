#!/usr/bin/env python3
"""
EmailRecon v2.0 - Website Email Enumeration Tool
Developer : Zawar Ahmed
Language  : Python 3
"""

from bs4 import BeautifulSoup
import requests
import requests.exceptions
import urllib.parse
import urllib.robotparser
from collections import deque
import re
import argparse
import sys
import time
from datetime import datetime

BANNER = """
\033[36m
   ______                 _ _ ____
  |  ____|               (_) |  _ \\
  | |__   _ __ ___   __ _ _| | |_) | ___  ___ _ __
  |  __| | '_ ` _ \\ / _` | | |  _ < / _ \\/ __| '_ \\
  | |____| | | | | | (_| | | | |_) |  __/ (__| | | |
  |______|_| |_| |_|\\__,_|_|_|____/ \\___|\\___|_| |_|
\033[0m
  \033[1mWebsite Email Enumeration Tool\033[0m
  ----------------------------------------------------
   Developer : Zawar Ahmed
   Language  : Python 3
  ----------------------------------------------------
"""

EMAIL_RE = re.compile(r"[a-z0-9\.\-+_]+@[a-z0-9\.\-+_]+\.[a-z]+", re.I)


def print_banner():
    print(BANNER)


def normalize_url(link, base_url, path):
    """Resolve a relative/absolute link and strip fragment."""
    link = link.split('#')[0].strip()
    if not link:
        return None
    if link.startswith('//'):
        parts = urllib.parse.urlsplit(base_url)
        link = parts.scheme + ':' + link
    elif link.startswith('/'):
        link = base_url + link
    elif not link.startswith('http'):
        link = urllib.parse.urljoin(path, link)
    return link


def load_robots(base_url, user_agent):
    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.set_url(urllib.parse.urljoin(base_url, '/robots.txt'))
        rp.read()
        return rp
    except Exception:
        return None


def fetch_target_headers(url, timeout, verbose=True):
    """Fetch and return the HTTP response headers of the target site."""
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (compatible; EmailRecon/2.0; +https://example.com/bot)'
    })
    try:
        response = session.get(url, timeout=timeout)
    except requests.exceptions.RequestException as e:
        if verbose:
            print(f"  \033[31m[error]\033[0m Could not fetch headers: {e}")
        return None, None

    headers = dict(response.headers)

    if verbose:
        print("  \033[1mTarget HTTP Headers:\033[0m")
        print("  ----------------------------------------------------")
        for key, value in headers.items():
            print(f"    \033[36m{key}\033[0m: {value}")
        print("  ----------------------------------------------------")

        interesting = ['Server', 'X-Powered-By', 'X-AspNet-Version', 'X-Generator', 'Via']
        found = {k: v for k, v in headers.items() if k in interesting}
        if found:
            print("  \033[1mTech Fingerprint:\033[0m")
            for k, v in found.items():
                print(f"    \033[33m{k}\033[0m: {v}")
            print()

        security_headers = ['Strict-Transport-Security', 'Content-Security-Policy',
                             'X-Frame-Options', 'X-Content-Type-Options', 'Referrer-Policy']
        missing = [h for h in security_headers if h not in headers]
        if missing:
            print("  \033[1mMissing Security Headers:\033[0m")
            for h in missing:
                print(f"    \033[31m-\033[0m {h}")
            print()

    return headers, response.status_code


def sanitize_filename(url):
    parts = urllib.parse.urlsplit(url)
    name = parts.netloc.replace(':', '_') or 'target'
    return name


def crawl(start_url, max_pages, delay, timeout, respect_robots, same_domain=False,
          max_host_failures=2, verbose=True, show_errors=False):
    urls = deque([start_url])
    queued = {start_url}
    scraped_urls = set()
    emails = set()
    count = 0
    failed_requests = 0
    host_failures = {}   # netloc -> consecutive failure count
    dead_hosts = set()   # netloc -> gave up on this host

    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (compatible; EmailRecon/2.0; +https://example.com/bot)'
    })

    start_parts = urllib.parse.urlsplit(start_url)
    site_base = '{0.scheme}://{0.netloc}'.format(start_parts)
    start_netloc = start_parts.netloc
    robots = load_robots(site_base, session.headers['User-Agent']) if respect_robots else None

    try:
        while urls and count < max_pages:
            url = urls.popleft()
            if url in scraped_urls:
                continue

            parts = urllib.parse.urlsplit(url)
            netloc = parts.netloc

            if netloc in dead_hosts:
                continue

            if same_domain and netloc != start_netloc:
                continue

            if robots and not robots.can_fetch(session.headers['User-Agent'], url):
                if verbose:
                    print(f"  \033[33m[skip - robots.txt]\033[0m {url}")
                continue

            count += 1
            scraped_urls.add(url)

            base_url = '{0.scheme}://{0.netloc}'.format(parts)
            path = url[:url.rfind('/') + 1] if '/' in parts.path else url

            if verbose:
                print(f"  \033[36m[{count}]\033[0m Processing {url}")

            try:
                response = session.get(url, timeout=timeout)
                if response.status_code >= 400:
                    continue
            except requests.exceptions.RequestException as e:
                failed_requests += 1
                host_failures[netloc] = host_failures.get(netloc, 0) + 1
                if verbose and show_errors:
                    print(f"      \033[31m[error]\033[0m {e}")
                if host_failures[netloc] >= max_host_failures:
                    dead_hosts.add(netloc)
                    if verbose and show_errors:
                        print(f"      \033[33m[!] {netloc} unreachable, skipping remaining links to this host\033[0m")
                continue

            new_emails = set(EMAIL_RE.findall(response.text))
            if new_emails and verbose:
                for m in new_emails:
                    if m not in emails:
                        print(f"      \033[32m[found]\033[0m {m}")
            emails.update(new_emails)

            content_type = response.headers.get('Content-Type', '')
            if 'html' not in content_type:
                continue

            soup = BeautifulSoup(response.text, features="lxml")
            for anchor in soup.find_all("a"):
                href = anchor.attrs.get('href', '')
                link = normalize_url(href, base_url, path)
                if not link:
                    continue
                if link not in queued and link not in scraped_urls:
                    urls.append(link)
                    queued.add(link)

            if delay:
                time.sleep(delay)

    except KeyboardInterrupt:
        print('\n  \033[33m[-] Interrupted by user, wrapping up...\033[0m')

    return emails, count, failed_requests


def save_results(output_path, target_url, pages_scanned, elapsed, target_headers, emails):
    with open(output_path, 'w') as f:
        f.write(f"# EmailRecon results for {target_url}\n")
        f.write(f"# Scanned {pages_scanned} pages on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"# Time elapsed: {elapsed:.2f}s\n\n")

        if target_headers:
            f.write("## HTTP Headers\n")
            for key, value in target_headers.items():
                f.write(f"{key}: {value}\n")
            f.write("\n")

        f.write("## Emails Found\n")
        for mail in sorted(emails):
            f.write(mail + '\n')

    print(f"  \033[32m[+] Results saved to {output_path}\033[0m")


def main():
    parser = argparse.ArgumentParser(description="EmailRecon - Website Email Enumeration Tool")
    parser.add_argument('-u', '--url', required=True, help='Target URL to scan (required)')
    parser.add_argument('-o', '--output', help='Save found emails to a file (default: auto-named file, always saved)')
    parser.add_argument('--no-save', action='store_true', help='Do not save results to a file')
    parser.add_argument('--headers', action='store_true', help='Fetch and display the target site\'s HTTP response headers')
    parser.add_argument('-m', '--max-pages', type=int, default=100, help='Max pages to crawl (default: 100)')
    parser.add_argument('-d', '--delay', type=float, default=0.0, help='Delay in seconds between requests (default: 0)')
    parser.add_argument('-t', '--timeout', type=float, default=10.0, help='Request timeout in seconds (default: 10)')
    parser.add_argument('--ignore-robots', action='store_true', help='Do not respect robots.txt')
    parser.add_argument('--same-domain', action='store_true', help='Only crawl links on the exact same host as the start URL (skip other subdomains)')
    parser.add_argument('--max-host-failures', type=int, default=2, help='Skip a host after this many consecutive failures (default: 2)')
    parser.add_argument('--show-errors', action='store_true', help='Show detailed connection/timeout errors per request (hidden by default)')
    parser.add_argument('-q', '--quiet', action='store_true', help='Only print final results')
    args = parser.parse_args()

    print_banner()

    target_url = args.url.strip()
    if not target_url.startswith('http'):
        target_url = 'https://' + target_url

    print(f"\n  \033[1mTarget:\033[0m {target_url}")
    print(f"  \033[1mStarted:\033[0m {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("  ----------------------------------------------------\n")

    target_headers = None
    if args.headers:
        target_headers, status = fetch_target_headers(target_url, args.timeout, verbose=not args.quiet)
        print()

    start_time = time.time()
    emails, pages_scanned, failed_requests = crawl(
        target_url,
        max_pages=args.max_pages,
        delay=args.delay,
        timeout=args.timeout,
        respect_robots=not args.ignore_robots,
        same_domain=args.same_domain,
        max_host_failures=args.max_host_failures,
        verbose=not args.quiet,
        show_errors=args.show_errors,
    )
    elapsed = time.time() - start_time

    print("\n  ======================================================")
    print(f"  \033[1mScan Complete\033[0m")
    print(f"  Pages scanned : {pages_scanned}")
    print(f"  Emails found  : {len(emails)}")
    if failed_requests:
        print(f"  Failed reqs   : {failed_requests} \033[90m(use --show-errors for details)\033[0m")
    print(f"  Time elapsed  : {elapsed:.2f}s")
    print("  ======================================================\n")

    if emails:
        print("  \033[1mResults:\033[0m")
        for mail in sorted(emails):
            print(f"    - {mail}")
    else:
        print("  No email addresses found.")

    if not args.no_save:
        output_path = args.output
        if not output_path:
            ts = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = f"emailrecon_{sanitize_filename(target_url)}_{ts}.txt"
        save_results(output_path, target_url, pages_scanned, elapsed, target_headers, emails)
    elif emails:
        try:
            answer = input("  \033[33m[?] You used --no-save. Save results now? (y/N): \033[0m").strip().lower()
        except (EOFError, KeyboardInterrupt):
            answer = 'n'
        if answer == 'y':
            ts = datetime.now().strftime('%Y%m%d_%H%M%S')
            default_name = f"emailrecon_{sanitize_filename(target_url)}_{ts}.txt"
            try:
                custom = input(f"      Filename [{default_name}]: ").strip()
            except (EOFError, KeyboardInterrupt):
                custom = ''
            output_path = custom or default_name
            save_results(output_path, target_url, pages_scanned, elapsed, target_headers, emails)

    print()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\n[-] Closing!')
        sys.exit(0)
