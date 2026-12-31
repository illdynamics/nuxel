#!/usr/bin/env python3
"""Refresh authorized ZeroTier interface exceptions in Nuxel's own chains.

No new base chains, no forwarding exception, no NAT, no wildcard trust.
Must run under the firewall transaction lock; membership failure leaves the
last verified policy unchanged and exits nonzero.
"""
import json
import re
import subprocess
import sys

TABLES = {'nuxel_app_firewall', 'nuxel_raw', 'nuxel_system', 'nuxel_log',
          'nuxel_vpn_egress', 'nuxel_ifaces', 'nuxel_console_guard',
          'nuxel_vpn_killswitch'}
TAG = 'nuxel-authorized-zerotier'


def run(args, **kw):
    return subprocess.run(args, text=True, capture_output=True, check=True,
                          timeout=10, **kw).stdout


def authorized(networks):
    return sorted({n['portDeviceName'] for n in networks
                   if n.get('status') == 'OK' and n.get('type') == 'PRIVATE'
                   and re.fullmatch(r'[A-Za-z0-9_.-]{1,15}', n.get('portDeviceName', ''))})


def plan(objects, interfaces):
    lines = []
    for obj in objects:
        r = obj.get('rule', {})
        if r.get('family') == 'inet' and r.get('table') in TABLES and r.get('comment') == TAG:
            lines.append('delete rule inet %s %s handle %d' % (r['table'], r['chain'], r['handle']))
    for obj in objects:
        c = obj.get('chain', {})
        if c.get('family') != 'inet' or c.get('table') not in TABLES:
            continue
        hook = c.get('hook')
        if hook not in ('input', 'output', 'prerouting'):
            continue
        for iface in interfaces:
            lines.append('insert rule inet %s %s %s %s counter accept comment "%s"' % (
                c['table'], c['name'], 'oifname' if hook == 'output' else 'iifname',
                json.dumps(iface), TAG))
    return '\n'.join(lines) + '\n'


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or not all(a in ('--apply', '--dry-run') for a in args):
        raise SystemExit('usage: %s [--dry-run|--apply] (applies only with --apply; dry run otherwise)' % sys.argv[0])
    if '--dry-run' in args:
        args.remove('--dry-run')
    if not all(a in ('--apply', '--dry-run') for a in args):
        raise SystemExit('unknown arguments')
    networks = json.loads(run(['zerotier-cli', '-j', 'listnetworks']))
    objects = json.loads(run(['nft', '-j', 'list', 'ruleset']))['nftables']
    batch = plan(objects, authorized(networks))
    if batch.strip():
        run(['nft', '-c', '-f', '-'], input=batch)
        if '--apply' not in args:
            print(batch, end='')
        else:
            run(['nft', '-f', '-'], input=batch)


if __name__ == '__main__':
    main()
