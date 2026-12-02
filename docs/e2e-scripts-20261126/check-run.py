#!/usr/bin/env python3
"""最终一轮的核对与留档：步骤是否全部 OK、管理中心是否 4/4 在线、日志里有没有错误行，并写 RESULT.md。

用法：check-run.py <运行目录> [--manifest <release-manifest.json>]

“零错误”分两层：每一部的退出码都是 0（steps.tsv），以及 transcripts/日志里没有被忽略的错误。
第二层用一组正则扫全部日志，命中逐条列出来供人判断——apt 的提示、脚本自己打印的“排除项”说明都算命中，
所以这里不自动下结论，只保证没有错误行被漏看。
"""
import argparse
import json
import re
import sys
from pathlib import Path

from console_release import audit as audit_console
from stage_packages import PACKAGE_KEYS, manifest_hashes
from enrollment_evidence import check_cohort
from gateway_status import GATEWAYS, online_gateways

SUSPICIOUS = re.compile(
    r'(?i)\berror\b|\bfailed\b|\bfailure\b|\bfatal\b|traceback|panicked|\bdenied\b|\brefused\b|'
    r'Input/output|\bEIO\b|No such file|cannot |\bcannot\b|unable to|exit code [1-9]|\brc=[1-9]|E2E-EXIT [1-9]|'
    r'\bE: |W: .*(error|failed)|FAILED\b|TIMEOUT|not ready|未达标|\bFAIL\b')
# 明确属于正常输出的行：例如 agent 测试里 “0 failed”、脚本对保护性拒绝的说明文字
BENIGN = [
    re.compile(r'^test result: ok\. \d+ passed; 0 failed'),
    re.compile(r'(?i)0 failed'),
]


def check_package_receipts(run, steps, manifest):
    pin = run / 'release-pair.txt'
    expected = pin.read_text().split() if pin.exists() else None
    if expected is None and not any('coreSha256=' in row[-1] or 'agentSha256=' in row[-1] for row in steps):
        reason = '历史步骤未保存逐机发行包摘要'
        if manifest is not None:
            return ['无法将四个网关的已装制品与指定发行清单配对'], reason
        return [], reason
    errors = []
    for gateway in GATEWAYS:
        rows = [row for row in steps if len(row) == 4 and row[1:3] == ['OK', 'install-' + gateway]]
        if len(rows) != 1:
            errors.append(f'{gateway} 缺少唯一的成功安装步骤')
            continue
        match = re.match(r'^coreSha256=([a-f0-9]{64}) agentSha256=([a-f0-9]{64})(?: |$)', rows[0][3])
        if not match:
            errors.append(f'{gateway} 缺少唯一的安装配对回执')
            continue
        pair = list(match.groups())
        if expected is None:
            expected = pair
        if pair != expected:
            errors.append(f'{gateway} 安装配对与本轮摘要不同')
        log = run / 'logs' / f'install-{gateway}.log'
        receipt = f'PACKAGE-PAIR core={pair[0]} agent={pair[1]}'
        receipts = {line for line in log.read_text(errors='replace').splitlines()
                    if line.startswith('PACKAGE-PAIR ')} if log.is_file() else set()
        if receipts != {receipt}:
            errors.append(f'{gateway} 网关下载日志未确认安装配对')
    if manifest is not None and expected != [manifest.get(key, {}).get('sha256') for key in ('core', 'agent')]:
        errors.append('Core/Agent 配对与指定发行清单不同')
    return errors, '发行包配对核验失败' if errors else '四份网关下载回执与安装配对一致'


def check_six_packages(run, steps, manifest):
    pin = run / 'release-packages.txt'
    has_steps = any('addonSha256=' in row[-1] for row in steps)
    snapshot = run / 'gateway-manifest.json'
    has_manifest = manifest is not None and (any(key in manifest for key in ('gwt', 'deployment', 'wires'))
                                             or 'deb' in manifest.get('networking', {}))
    logs = [run / 'logs' / f'install-{gateway}.log' for gateway in GATEWAYS]
    receipts = [{line for line in log.read_text(errors='replace').splitlines() if line.startswith('PACKAGE-SET ')}
                if log.is_file() else set() for log in logs]
    if not (snapshot.exists() or pin.exists() or has_steps or has_manifest or any(receipts)):
        return [], None
    hashes = pin.read_text().split() if pin.is_file() else []
    if len(hashes) != len(PACKAGE_KEYS) or not all(re.fullmatch('[a-f0-9]{64}', value) for value in hashes):
        return ['缺少完整的六组件起始摘要'], None
    errors = []
    try:
        if not snapshot.is_file():
            errors.append('缺少运行开始时登记的六组件发行清单')
        else:
            recorded = json.loads(snapshot.read_text())
            if manifest_hashes(recorded) != hashes:
                errors.append('起始清单与六组件摘要不同')
            if manifest is not None and (manifest_hashes(manifest) != hashes or
                    any(recorded[key]['revision'] != manifest[key]['revision'] for key in PACKAGE_KEYS)):
                errors.append('六组件摘要或构建提交与指定发行清单不同')
    except (ValueError, TypeError) as exc:
        errors.append(str(exc))
    expected = 'PACKAGE-SET ' + ' '.join(hashes)
    detail = [f'coreSha256={hashes[0]}', f'agentSha256={hashes[1]}', 'addonSha256=' + ','.join(hashes[2:])]
    for gateway, actual in zip(GATEWAYS, receipts):
        rows = [row for row in steps if len(row) == 4 and row[1:3] == ['OK', 'install-' + gateway]]
        if len(rows) != 1 or rows[0][3].split()[:3] != detail or actual != {expected}:
            errors.append(f'{gateway} 六组件安装步骤或已装载荷回执不符')
    return errors, '六组件核验失败' if errors else '四台网关的六组件安装回执与本轮摘要一致'


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('run', type=Path)
    parser.add_argument('--manifest', type=Path)
    options = parser.parse_args()
    run = options.run.resolve()
    steps = [line.split('\t', 3) for line in (run / 'steps.tsv').read_text().splitlines() if line.strip()]
    failed = [row for row in steps if len(row) != 4 or row[1] != 'OK']
    required = {'wipe', 'ca', 'console', 'verify'}
    required.update(f'{part}-{gateway}' for gateway in GATEWAYS for part in ('install', 'enroll'))
    missing = sorted(required - {row[2] for row in steps if len(row) == 4 and row[1] == 'OK'})
    verify = (run / 'verify.txt').read_text().strip().splitlines() if (run / 'verify.txt').exists() else []
    online = online_gateways(verify)
    transcript = run / 'transcript.log'
    passed_banner = transcript.exists() and 'ALL STEPS PASSED' in transcript.read_text(errors='replace').splitlines()

    hits, warns = [], []
    for path in sorted(list(run.glob('*.log')) + list((run / 'logs').glob('*.log'))):
        for number, line in enumerate(path.read_text(errors='replace').splitlines(), 1):
            line = re.sub(r'\x1b\[[0-9;]*m', '', line)
            if SUSPICIOUS.search(line) and not any(b.search(line) for b in BENIGN):
                hits.append(f'{path.relative_to(run)}:{number}: {line[:220]}')
            elif re.search(r'(?i)\bwarn', line):
                warns.append(f'{path.relative_to(run)}:{number}: {line[:220]}')

    if options.manifest and not options.manifest.is_file():
        parser.error(f'找不到指定发行清单 {options.manifest}')
    manifest = json.loads(options.manifest.read_text()) if options.manifest else None
    if options.manifest and (not isinstance(manifest, dict) or any(
            not isinstance(manifest.get(key, {}), dict) for key in PACKAGE_KEYS)):
        parser.error('发行清单和组件条目必须为 JSON 对象')
    pair_errors, pair_status = check_package_receipts(run, steps, manifest)
    six_errors, six_status = check_six_packages(run, steps, manifest)
    require_enrollment = (run / 'release-packages.txt').exists() or any(
        len(row) == 4 and row[2].startswith('enroll-') and row[3].startswith('Kura CSR ') for row in steps)
    enrollment_errors = check_cohort(run, GATEWAYS, steps) if require_enrollment else []
    if manifest is not None and manifest.get('failed', 0) != 0:
        pair_errors.append('指定发行清单记录了构建失败')
    # 供手册引用：错误、警告逐条列出；警告再按文本汇总（只数 logs/ 里的，transcript 是它们的回显）
    warning_kinds = {}
    for entry in warns:
        if entry.startswith('logs/'):
            message = entry.split(': ', 1)[1]
            warning_kinds[message] = warning_kinds.get(message, 0) + 1
    (run / 'scan.json').write_text(json.dumps({'errors': hits, 'warnings': warns, 'warningKinds': warning_kinds},
                                              indent=2, ensure_ascii=False) + '\n')
    lines = ['# 最终一轮结果', '',
             f'- 运行目录：`{run}`',
             f'- 步骤：{len(steps)} 步，{len(steps) - len(failed)} 步 OK，{len(failed)} 步失败；transcript 末尾 {"有" if passed_banner else "没有"} `ALL STEPS PASSED`',
             f'- 管理中心终验：{len(online)}/4 台 online=True 且 kuraAvailable=True',
             f'- 日志扫描：{len(hits)} 行命中错误类模式，{len(warns)} 行命中警告类模式，逐条判断']
    lines.append(f'- 制品核对：{pair_status}')
    lines.extend(f'- {message}' for message in pair_errors)
    if six_status:
        lines.append(f'- 六组件核对：{six_status}')
    lines.extend(f'- {message}' for message in six_errors)
    console_error = None
    try:
        console_receipt = audit_console(run, steps, manifest)
        if console_receipt:
            lines.append(f"- 中心运行镜像与源码已核对：`{console_receipt['image']}` @ `{console_receipt['revision']}`")
        else:
            lines.append('- 本次归档缺少中心运行镜像回执。')
    except (OSError, ValueError) as exc:
        console_error = str(exc)
        lines.append(f'- 中心镜像核验失败：{exc}')
    if require_enrollment:
        lines.append('- 方案 A 登记核对：' + ('未通过' if enrollment_errors else '四个独立 CSR、证书、绑定回执和在线身份均已核对'))
        lines.extend(f'- {message}' for message in enrollment_errors)
    if missing:
        lines.append('- 缺少成功步骤：' + ', '.join(missing))
    if manifest:
        lines += ['', '## 提供的发行清单', '']
        for key in PACKAGE_KEYS:
            item = manifest.get(key)
            if isinstance(item, dict) and all(isinstance(item.get(field), str) for field in ('deb','sha256','revision')):
                lines.append(f"- {key}：`{Path(item['deb']).name}`  SHA-256 `{item['sha256']}`  源码 {item['revision'][:10]}")
        console = manifest.get('console')
        if isinstance(console, dict) and all(isinstance(console.get(key), str) for key in ('image', 'revision')):
            lines.append(f"- 管理中心镜像：`{console['image']}`  源码 {console['revision'][:10]}")
    lines += ['', '## 步骤（steps.tsv 原文）', '', '| 时间 | 结果 | 步骤 | 说明 |', '|---|---|---|---|']
    lines += ['| ' + ' | '.join(row) + ' |' for row in steps]
    lines += ['', '## 管理中心终验（verify.txt 原文）', '', '```', *verify, '```', '', '## 日志扫描命中（错误类，逐条判断）', '']
    lines += ['```', *hits, '```'] if hits else ['（没有命中）']
    lines += ['', '## 截图', ''] + [f'- `{p.name}`' for p in sorted((run / 'screenshots').glob('*.png'))] if (run / 'screenshots').exists() else []
    (run / 'RESULT.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines[:6]))
    for hit in hits:
        print('  E', hit)
    for hit in warns:
        print('  W', hit)
    print(f'wrote {run / "RESULT.md"}')
    return 0 if not failed and not missing and not pair_errors and not six_errors and not console_error and not enrollment_errors and len(online) == len(GATEWAYS) and passed_banner else 1


if __name__ == '__main__':
    sys.exit(main())
