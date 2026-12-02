#!/usr/bin/env python3
"""Explicit on-device reload test; --apply required. Root, live nftables.

Caller must preserve management access and arm an independent rollback timer.
This tests atomic replacement, idempotency, and unrelated-table preservation.
It does not test tethering, application isolation or physical clients.
"""
import argparse
import hashlib
import subprocess


def run(*args, check=True, data=None):
    result = subprocess.run(args, input=data, text=True, capture_output=True,
                            timeout=45)
    if check and result.returncode:
        raise RuntimeError(result.stderr or result.stdout)
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--apply', action='store_true', required=True)
    p.parse_args()
    table = 'nuxel_stabilization_sentinel'
    if run('nft', 'list', 'table', 'inet', table, check=False).returncode == 0:
        raise RuntimeError('sentinel already exists; refusing to alter it')
    run('nft', 'add', 'table', 'inet', table)
    try:
        # Invalid batches must leave the complete live policy intact.
        before = run('nft', '-s', 'list', 'ruleset').stdout
        bad = run('nft', '-f', '-', check=False,
                  data='delete table inet '+table+'\ninvalid-stabilization-command\n')
        assert bad.returncode != 0
        assert before == run('nft', '-s', 'list', 'ruleset').stdout
        print('PASS: rejected transaction leaves live rules intact')
        digests = []
        for _ in range(2):
            run('/usr/bin/nuxel-firewall.sh', 'apply', '--no-rollback-timer')
            run('nft', 'list', 'table', 'inet', table)
            forward = run('nft', 'list', 'chain', 'inet', 'nuxel_app_firewall', 'forward').stdout
            assert forward.count('comment "nuxel-cellular-clat"') == 2
            rules = run('nft', '-s', 'list', 'ruleset').stdout
            digests.append(hashlib.sha256(rules.encode()).hexdigest())
        assert digests[0] == digests[1], 'reload duplicated or changed rules'
        print('PASS: repeated reload is identical; CLAT and unrelated table preserved')
    finally:
        run('nft', 'delete', 'table', 'inet', table)


if __name__ == '__main__':
    main()
