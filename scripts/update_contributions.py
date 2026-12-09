"""Refresh merged upstream contributions as a strict symmetrical 3-line pure HTML table."""
import html
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / 'README.md'
CONFIG = ROOT / 'scripts' / 'contributions.json'
DIFF_DIR = ROOT / 'assets' / 'portfolio' / 'diff'
START = '<!-- contributions:start -->'
END = '<!-- contributions:end -->'

STAR_LOGO = (
    'data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxNiAxNiIgZmlsbD0iI2ZmZDY0NiI%2B'
    'PHBhdGggZD0iTTggLjI1YS43NS43NSAwIDAgMSAuNjczLjQxOGwxLjg4MiAzLjgxNSA0LjIxLjYxMmEuNzUuNzUgMCAwIDEgLjQxNiAxLjI3OWwtMy4wNDYgMi45Ny43MTkgNC4x'
    'OTJhLjc1Ljc1IDAgMCAxLTEuMDg4Ljc5MUw4IDEyLjM0N2wtMy43NjYgMS45OGEuNzUuNzUgMCAwIDEtMS4wODgtLjc5bC43Mi00LjE5NEwuODE4IDYuMzc0YS43NS43NSAwIDAg'
    'MSAuNDE2LTEuMjhsNC4yMS0uNjExTDcuMzI3LjY2OEEuNzUuNzUgMCAwIDEgOCAuMjVaIi8%2BPC9zdmc%2B'
)

EXTENSIBLE_TEMPLATE = """<!-- 新增开源项目标准模板（复制后取消注释并替换字段）：
<tr>
<td width="30%" valign="top">
<a href="https://github.com/OWNER/REPO"><b>ProjectName</b></a>&nbsp;<a href="https://github.com/OWNER/REPO/stargazers"><img src="https://img.shields.io/github/stars/OWNER/REPO?style=flat-square&amp;logo=github&amp;label=Stars&amp;labelColor=17221c&amp;color=243b2c" height="18" align="absmiddle" alt="ProjectName Stars" /></a><br/>
极简一句话项目定位（1～2 行内）。<br/>
<sub>Organization · Domain Tag</sub>
</td>
<td width="70%" valign="top">
<b>PR 核心标题</b>&nbsp;<a href="https://github.com/OWNER/REPO/pull/123"><img src="https://img.shields.io/badge/PR-%23123-243b2c?style=flat-square&amp;logo=git&amp;logoColor=d6fc68&amp;labelColor=17221c" height="18" align="absmiddle" alt="PR #123" /></a>&nbsp;<a href="https://github.com/OWNER/REPO/pull/123/files"><img src="assets/portfolio/diff/owner__repo__123.svg" height="18" align="absmiddle" alt="+100 -10" /></a><br/>
1～2 句精炼的核心改动说明与解决的问题。<br/>
<sub>✓ 测试覆盖率或回归验证结果（可选）</sub>
</td>
</tr>
-->"""


def api_headers():
    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    headers = {
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': 'profile-contributions',
    }
    if token:
        headers['Authorization'] = f'Bearer {token}'
    return headers


def api_get_json(url, headers):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=45) as response:
        return json.load(response)


def fetch_merged(username, headers):
    all_items = []
    for page in range(1, 11):
        query = urllib.parse.urlencode({
            'q': f'is:pr is:merged author:{username}',
            'sort': 'updated',
            'order': 'desc',
            'per_page': 100,
            'page': page,
        })
        data = api_get_json('https://api.github.com/search/issues?' + query, headers)
        if data.get('incomplete_results') or data.get('total_count', 0) > 1000:
            raise RuntimeError('Incomplete GitHub search; existing contribution list preserved.')
        all_items.extend(data['items'])
        if len(all_items) >= data['total_count']:
            return all_items
    raise RuntimeError('Search did not finish; existing contribution list preserved.')


def fetch_pr_stats(repo, number, headers):
    data = api_get_json(f'https://api.github.com/repos/{repo}/pulls/{number}', headers)
    return {
        'additions': int(data.get('additions', 0)),
        'deletions': int(data.get('deletions', 0)),
        'changed_files': int(data.get('changed_files', 0)),
    }


def fetch_repo_meta(repo, headers):
    data = api_get_json(f'https://api.github.com/repos/{repo}', headers)
    owner = data.get('owner', {}).get('login', repo.split('/')[0])
    topics = data.get('topics') or []
    domain = ' / '.join(topics[:2]) if topics else (data.get('language') or 'Open Source')
    return {
        'display_name': data.get('name', repo.split('/')[-1]),
        'organization': owner,
        'domain': domain,
        'description': data.get('description') or '',
    }


def compute_diff_blocks(additions, deletions):
    total = additions + deletions
    if total == 0:
        return ['neutral'] * 5
    if total < 5:
        return ['add'] * additions + ['del'] * deletions + ['neutral'] * (5 - total)
    if additions == 0:
        return ['del'] * 5
    if deletions == 0:
        return ['add'] * 5
    add_blocks = max(1, min(4, round(5 * additions / total)))
    del_blocks = 5 - add_blocks
    return ['add'] * add_blocks + ['del'] * del_blocks


def build_diffstat_svg(additions, deletions):
    add_str = f'+{additions:,}'
    del_str = f'-{deletions:,}'
    char_w = 7.0
    x_add = 8.0
    add_w = len(add_str) * char_w
    x_del = x_add + add_w + 6.0
    del_w = len(del_str) * char_w
    x_blocks = x_del + del_w + 8.0
    blocks_w = 5 * 7 + 4 * 2
    width = int(round(x_blocks + blocks_w + 8.0))

    palette = {'add': '#3fb950', 'del': '#f85149', 'neutral': '#3d444d'}
    blocks = compute_diff_blocks(additions, deletions)
    rects = []
    for idx, kind in enumerate(blocks):
        bx = x_blocks + idx * 9
        rects.append(f'<rect x="{bx:.1f}" y="6.5" width="7" height="7" rx="1.5" fill="{palette[kind]}"/>')

    mono_font = 'ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,Liberation Mono,monospace'
    label = f'{add_str} {del_str}'
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="20" viewBox="0 0 {width} 20" '
        f'role="img" aria-label="{label}">'
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="19" rx="5" fill="#141918" stroke="#2c3733"/>'
        f'<text x="{x_add:.1f}" y="13.8" font-family="{mono_font}" font-weight="700" font-size="11.5" fill="#3fb950">{add_str}</text>'
        f'<text x="{x_del:.1f}" y="13.8" font-family="{mono_font}" font-weight="700" font-size="11.5" fill="#f85149">{del_str}</text>'
        + ''.join(rects)
        + '</svg>'
    )


def diff_svg_relpath(repo, number):
    slug = re.sub(r'[^a-zA-Z0-9._-]+', '-', repo.replace('/', '__')).lower()
    return f'assets/portfolio/diff/{slug}__{number}.svg'


def safe_html(value):
    return html.escape(' '.join(value.split()), quote=True)


def render_pr_block(item, repo, descriptions, rel_diff, stats):
    """Strict 3-line pure-HTML PR entry (no <p>, no blank lines, all badges height=18)."""
    number = item['number']
    url = html.escape(item['html_url'], quote=True)
    pr_badge_url = (
        f'https://img.shields.io/badge/PR-%23{number}-243b2c'
        '?style=flat-square&amp;logo=git&amp;logoColor=d6fc68&amp;labelColor=17221c'
    )
    diff_alt = f'+{stats["additions"]:,} -{stats["deletions"]:,}'
    badges = (
        f'<a href="{url}"><img src="{pr_badge_url}" height="18" align="absmiddle" alt="PR #{number}" /></a>&nbsp;'
        f'<a href="{url}/files"><img src="{rel_diff}" height="18" align="absmiddle" alt="{diff_alt}" /></a>'
    )

    entry = descriptions.get(f'{repo}#{number}')
    title = safe_html(item['title'])
    summary = ''
    verification = []

    if isinstance(entry, dict):
        title = safe_html(entry.get('title', item['title']))
        summary = safe_html(entry.get('summary', ''))
        verification = [safe_html(v) for v in (entry.get('verification') or []) if str(v).strip()]
    elif isinstance(entry, str) and entry.strip():
        cleaned = ' '.join(entry.split())
        if '：' in cleaned:
            raw_title, raw_summary = cleaned.split('：', 1)
            title = safe_html(raw_title)
            summary = safe_html(raw_summary)
        else:
            title = safe_html(cleaned)

    lines = [f'<b>{title}</b>&nbsp;{badges}']
    if summary:
        lines.append(summary)
    if verification:
        lines.append(f'<sub>✓ {" · ".join(verification)}</sub>')
    return '<br/>\n'.join(lines)


def render(items, config, headers):
    username_lower = config['username'].lower()
    auto_discover = bool(config.get('auto_discover', True))
    whitelist = {name.lower(): name for name in config.get('repositories', [])}
    excluded = {name.lower() for name in config.get('exclude_repositories', [])}
    descriptions = config.get('descriptions', {})
    metadata = config.get('project_metadata', {})

    grouped = {}
    for item in items:
        repo = item['repository_url'].split('/repos/', 1)[-1]
        repo_lower = repo.lower()
        merged_at = item.get('pull_request', {}).get('merged_at')
        if not merged_at:
            continue
        owner_lower = repo_lower.split('/', 1)[0]
        if owner_lower == username_lower or repo_lower in excluded:
            continue
        if not auto_discover and repo_lower not in whitelist:
            continue
        canonical_repo = whitelist.get(repo_lower, repo)
        grouped.setdefault(canonical_repo, {})[item['number']] = item

    if not grouped:
        raise RuntimeError('No matching merged contributions returned; existing table preserved.')

    DIFF_DIR.mkdir(parents=True, exist_ok=True)
    active_diff_files = set()
    rows = []

    for repo, by_number in grouped.items():
        prs = sorted(
            by_number.values(),
            key=lambda item: (item['pull_request']['merged_at'], item['number']),
            reverse=True,
        )
        info = metadata.get(repo)
        if info is None:
            info = fetch_repo_meta(repo, headers)

        repo_name = safe_html(info.get('display_name') or repo.split('/')[-1])
        repo_url = f'https://github.com/{repo}'
        org = safe_html(info.get('organization', ''))
        domain = safe_html(info.get('domain', ''))
        project_desc = safe_html(info.get('description', ''))

        stars_url = (
            f'https://img.shields.io/github/stars/{repo}'
            f'?style=flat-square&amp;logo={STAR_LOGO}'
            '&amp;label=Stars&amp;labelColor=17221c&amp;color=243b2c'
        )
        left_lines = [
            f'<a href="{repo_url}"><b>{repo_name}</b></a>&nbsp;'
            f'<a href="{repo_url}/stargazers"><img src="{stars_url}" height="18" align="absmiddle" alt="{repo_name} Stars" /></a>'
        ]
        if project_desc:
            left_lines.append(project_desc)
        meta_tags = ' · '.join(part for part in (org, domain) if part)
        if meta_tags:
            left_lines.append(f'<sub>{meta_tags}</sub>')

        pr_blocks = []
        for item in prs:
            number = item['number']
            stats = fetch_pr_stats(repo, number, headers)
            rel_diff = diff_svg_relpath(repo, number)
            diff_path = ROOT / rel_diff
            diff_path.write_text(build_diffstat_svg(stats['additions'], stats['deletions']), encoding='utf-8')
            active_diff_files.add(diff_path.name)
            pr_blocks.append(render_pr_block(item, repo, descriptions, rel_diff, stats))

        left_html = '<br/>\n'.join(left_lines)
        right_html = '<br/><br/>\n'.join(pr_blocks)
        row_html = (
            '<tr>\n'
            f'<td width="30%" valign="top">\n{left_html}\n</td>\n'
            f'<td width="70%" valign="top">\n{right_html}\n</td>\n'
            '</tr>'
        )
        rows.append((prs[0]['pull_request']['merged_at'], row_html))

    for stale in DIFF_DIR.glob('*.svg'):
        if stale.name not in active_diff_files:
            stale.unlink()

    body = '\n'.join(row for _, row in sorted(rows, reverse=True))
    return (
        '<table>\n'
        '<thead>\n'
        '<tr>\n'
        '<th width="30%" align="left">开源项目 / Project</th>\n'
        '<th width="70%" align="left">已合并贡献 / Contributions</th>\n'
        '</tr>\n'
        '</thead>\n'
        '<tbody>\n'
        f'{body}\n'
        f'{EXTENSIBLE_TEMPLATE}\n'
        '</tbody>\n'
        '</table>'
    )


def main():
    config = json.loads(CONFIG.read_text(encoding='utf-8'))
    original = README.read_text(encoding='utf-8')
    if original.count(START) != 1 or original.count(END) != 1 or original.index(START) >= original.index(END):
        raise RuntimeError('Invalid README markers; no changes made.')
    headers = api_headers()
    block = render(fetch_merged(config['username'], headers), config, headers)
    updated = original[:original.index(START)] + START + '\n' + block + '\n' + original[original.index(END):]
    if updated != original:
        README.write_text(updated, encoding='utf-8')


if __name__ == '__main__':
    main()
