"""Run verified Freerouting locally, with telemetry off and outbound HTTP(S) rejected.

This wrapper never imports a SES or modifies a KiCad board. The loopback rejector
has no forwarding implementation. This is not an operating-system sandbox.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
import re
from pathlib import Path
import socketserver
import subprocess
import sys
import threading

REPO_ROOT = Path(__file__).resolve().parents[1]
ROOT = REPO_ROOT / 'build/routing-tools'
JAR = ROOT / 'freerouting-2.4.1.jar'
JAVA = ROOT / 'jdk-25.0.4.1+1-jre/bin/java.exe'
JAR_SHA = '251101c3eeac22d7e7dfcf6796603279e5d1000283eb82d8f093780f7afc6aa9'


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dsn_layer_order(path):
    """Read KiCad DSN physical layer declarations, excluding padstack shapes."""
    text=Path(path).read_text(encoding='utf8')
    rows=re.findall(r'^\s{4}\(layer\s+("(?:[^"\\]|\\.)*"|[^\s()]+)\s*\n\s{6}\(type\s+(?:signal|power)\)',text,re.M)
    names=[json.loads(q) if q.startswith('"') else q for q in rows]
    if not names or len(set(names))!=len(names):
        raise ValueError('Missing/duplicate physical DSN layer declarations')
    return names


def file_record(path):
    return {'path': str(Path(path).resolve()), 'sha256': file_sha(path)}


def finish_record(record):
    if record is None:
        return None
    path = Path(record['path'])
    after = file_sha(path) if path.is_file() else None
    return {**record, 'sha256_after': after, 'unchanged': after == record['sha256']}


def write_receipt(path, record):
    """Write one completion record atomically; never certify an old SES."""
    path = Path(path)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)


class RejectHandler(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(2)
        try:
            # Never resolve or connect to the requested destination.
            data = self.request.recv(4096)
            first_line = data.split(b'\r\n', 1)[0].decode('ascii', errors='replace')
            self.server.rejected.append(first_line)
            self.request.sendall(b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
        except OSError:
            pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--router-help', action='store_true')
    parser.add_argument('--input', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--start-candidate', type=Path,
                        help='PCB which produced the input DSN; defaults to a same-stem .kicad_pcb when present')
    parser.add_argument('--layers', help='Boolean list in DSN layer order, e.g. true,false,false,true')
    parser.add_argument('--passes', type=int, default=20)
    parser.add_argument('--threads', type=int, default=1, help='Optimizer workers when --optimize is enabled')
    parser.add_argument('--optimize', action='store_true', help='Enable post-routing optimizer (off by default)')
    parser.add_argument('--fanout', action='store_true', help='Enable SMD fanout pre-pass (off by default)')
    parser.add_argument('--ignore-classes', help='Comma-separated net CLASS names, not net names')
    parser.add_argument('--run-name', default='local-run')
    args = parser.parse_args()
    if args.passes < 1 or args.threads < 1:
        parser.error('--passes and --threads must be positive integers')
    if file_sha(JAR) != JAR_SHA:
        parser.error('Freerouting JAR differs from verified official release')
    if not args.router_help:
        if not args.input or not args.output or not args.layers:
            parser.error('--input, --output and explicit --layers required')
        if not args.input.is_file():
            parser.error('Input file does not exist')
        if args.output.exists():
            parser.error('Refusing to overwrite an existing output; choose a new SES path')
        if not args.output.resolve().is_relative_to(REPO_ROOT / 'build'):
            parser.error('Output SES and receipt must remain inside repository build/')
        if Path(str(args.output) + '.receipt.json').exists():
            parser.error('Refusing to overwrite an existing run receipt')
        if any(v not in ('true', 'false') for v in args.layers.split(',')):
            parser.error('--layers must contain comma-separated true/false values')
        physical_layers=dsn_layer_order(args.input)
        if len(args.layers.split(','))!=len(physical_layers):
            parser.error('--layers length differs from physical DSN layer count')
        args.output.resolve().parent.mkdir(parents=True, exist_ok=True)
        if args.start_candidate is None:
            possible = args.input.with_suffix('.kicad_pcb')
            if possible.is_file():
                args.start_candidate = possible
        if args.start_candidate is not None and not args.start_candidate.is_file():
            parser.error('Start candidate PCB does not exist')
    if Path(args.run_name).name != args.run_name or args.run_name in ('.', '..'):
        parser.error('--run-name must be one directory name')
    run_dir = ROOT / 'runs' / args.run_name
    if run_dir.exists():
        parser.error('Run directory already exists; choose a fresh --run-name to preserve its invocation record')
    run_dir.mkdir(parents=True)
    started = datetime.now(timezone.utc).isoformat()
    input_record = file_record(args.input) if not args.router_help else None
    candidate_record = file_record(args.start_candidate) if args.start_candidate else None
    jar_record = file_record(JAR)
    with socketserver.ThreadingTCPServer(('127.0.0.1', 0), RejectHandler) as rejector:
        rejector.daemon_threads = True
        rejector.rejected = []
        threading.Thread(target=rejector.serve_forever, daemon=True).start()
        port = str(rejector.server_address[1])
        proxy = 'http://127.0.0.1:' + port
        cmd = [str(JAVA), '-Djava.awt.headless=true', '-Djava.net.useSystemProxies=false',
               '-Dhttp.proxyHost=127.0.0.1', '-Dhttp.proxyPort=' + port,
               '-Dhttps.proxyHost=127.0.0.1', '-Dhttps.proxyPort=' + port,
               '-DsocksProxyHost=127.0.0.1', '-DsocksProxyPort=' + port,
               '-Dhttp.nonProxyHosts=localhost|127.0.0.1',
               '-DsocksNonProxyHosts=localhost|127.0.0.1', '-jar', str(JAR)]
        if args.router_help:
            cmd += ['-help']
        else:
            cmd += ['-de', str(args.input.resolve()), '-do', str(args.output.resolve()),
                    '-mp', str(args.passes), '-mt', str(args.threads),
                    '--router.layers.routable=' + args.layers,
                    '--router.optimizer.enabled=' + str(args.optimize).lower(),
                    '--router.fanout.enabled=' + str(args.fanout).lower()]
            if args.ignore_classes:
                # v2.4.1's batch CliSettings maps only -mp/-mt. Its separate
                # legacy -inc parser is not merged into a headless routing job.
                cmd += ['--router.ignore_net_classes=' + args.ignore_classes]
        cmd += ['-da', '-l', 'en', '--gui.enabled=false', '--api_server.enabled=false',
                '--mcp_server.enabled=false', '--profile.allow_telemetry=false',
                '--profile.allow_contact=false', '--feature_flags.save_jobs=false',
                '--network.proxy_url=' + proxy, '--network.no_proxy=localhost,127.0.0.1',
                '--user_data_path=' + str(run_dir.resolve()),
                '--logging.console.level=DEBUG', '--logging.file.location=' + str(run_dir.resolve())]
        env = os.environ.copy()
        for key in list(env):
            if key.upper() in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS') or key.upper().startswith('FREEROUTING_'):
                del env[key]
        for key in ('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'http_proxy', 'https_proxy', 'all_proxy'):
            env[key] = proxy
        env['NO_PROXY'] = env['no_proxy'] = 'localhost,127.0.0.1'
        invocation = run_dir / 'invocation.json'
        invocation.write_text(json.dumps(cmd, indent=2) + '\n', encoding='utf-8')
        invocation_record = file_record(invocation)
        code, failure = None, None
        try:
            result = subprocess.run(cmd, cwd=run_dir, env=env)
            code = result.returncode
        except BaseException as error:
            failure = type(error).__name__
            raise
        finally:
            rejector.shutdown()
            (run_dir / 'rejected-network.json').write_text(json.dumps(rejector.rejected, indent=2), encoding='utf-8')
            if not args.router_help:
                input_final = finish_record(input_record)
                candidate_final = finish_record(candidate_record)
                jar_final = finish_record(jar_record)
                invocation_final = finish_record(invocation_record)
                output_record = file_record(args.output) if args.output.is_file() else None
                if output_record is not None:
                    output_record['bytes'] = args.output.stat().st_size
                unchanged = all(q is None or q['unchanged'] for q in (input_final, candidate_final, jar_final, invocation_final))
                complete = code == 0 and output_record is not None and output_record['bytes'] > 0 and unchanged and failure is None
                receipt = {'schema_version': 1, 'wrapper': 'scripts/run_local_router.py',
                           'dsn_layer_order': physical_layers,
                           'routing_layers_routable': [v=='true' for v in args.layers.split(',')],
                           'status': 'completed' if complete else 'failed',
                           'started_utc': started, 'finished_utc': datetime.now(timezone.utc).isoformat(),
                           'input_dsn': input_final, 'start_candidate': candidate_final,
                           'router_jar': jar_final, 'java_path': str(JAVA.resolve()),
                           'output_ses': output_record, 'exit_code': code, 'failure': failure,
                           'invocation': invocation_final, 'rejected_network_request_count': len(rejector.rejected)}
                write_receipt(str(args.output) + '.receipt.json', receipt)
        print('Local rejector blocked requests:', len(rejector.rejected))
        print('Run artifacts:', run_dir)
        return code if args.router_help or complete or code else 2


if __name__ == '__main__':
    sys.exit(main())
