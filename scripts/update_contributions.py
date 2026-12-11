"""Refresh merged upstream contributions with native GitHub-style diffstat SVGs."""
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
    domain = ' · '.join(topics[:2]) if topics else (data.get('language') or 'Open Source')
    return {
        'display_name': data.get('name', repo.split('/')[-1]),
        'organization': owner,
        'org_badge': '',
        'domain': domain,
        'description': data.get('description') or '',
    }


def compute_diff_blocks(additions, deletions):
    """Compute classic GitHub 5-block diffstat colors: ('add' | 'del' | 'neutral')."""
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
    """Generate a compact 20px-tall GitHub-native diffstat SVG (+add -del ■■■■■)."""
    add_str = f'+{additions:,}'
    del_str = f'-{deletions:,}'
    char_w = 7.0
    x_add = 8.0
    add_w = len(add_str) * char_w
    x_del = x_add + add_w + 6.0
    del_w = len(del_str) * char_w
    x_blocks = x_del + del_w + 8.0
    blocks_w = 5 * 7 + 4 * 2  # 43px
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
    """Render one PR as a clean compact block: Meta row -> Bold Title + Summary -> Optional Verification."""
    number = item['number']
    url = html.escape(item['html_url'], quote=True)
    diff_url = html.escape(item.get('diff_url') or f'{item["html_url"]}/files', quote=True)
    pr_badge_url = (
        f'https://img.shields.io/badge/PR-%23{number}-243b2c'
        '?style=flat-square&amp;logo=git&amp;logoColor=d6fc68&amp;labelColor=17221c'
    )
    diff_alt = f'+{stats["additions"]:,} -{stats["deletions"]:,}'
    meta_line = (
        f'<a href="{url}"><img src="{pr_badge_url}" height="20" align="absmiddle" alt="PR #{number}" /></a>&nbsp;'
        f'<a href="{diff_url}"><img src="{rel_diff}" height="20" align="absmiddle" alt="{diff_alt}" /></a>'
    )

    entry = descriptions.get(f'{repo}#{number}')
    if entry is None and ('summary' in item or 'verification' in item):
        entry = {
            'title': item.get('title', ''),
            'summary': item.get('summary', ''),
            'verification': item.get('verification') or [],
        }
    lines = [meta_line]

    if isinstance(entry, dict):
        title = safe_html(entry.get('title', item['title']))
        summary = safe_html(entry.get('summary', ''))
        verification = entry.get('verification') or []
        if summary:
            lines.append(f'<strong>{title}</strong><br/>{summary}')
        else:
            lines.append(f'<strong>{title}</strong>')
        if verification:
            chips = ' · '.join(f'<code>{safe_html(v)}</code>' for v in verification)
            lines.append(f'<sub>验证：{chips}</sub>')
    elif isinstance(entry, str) and entry.strip():
        cleaned = ' '.join(entry.split())
        if '：' in cleaned:
            title, summary = cleaned.split('：', 1)
            lines.append(f'<strong>{html.escape(title, quote=True)}</strong><br/>{html.escape(summary, quote=True)}')
        else:
            lines.append(f'<strong>{html.escape(cleaned, quote=True)}</strong>')
    else:
        lines.append(f'<strong>{safe_html(item["title"])}</strong>')

    return '<p>\n  ' + '<br/>\n  '.join(lines) + '\n</p>'


def render(items, config, headers):
    username_lower = config['username'].lower()
    auto_discover = bool(config.get('auto_discover', True))
    whitelist = {name.lower(): name for name in config.get('repositories', [])}
    excluded = {name.lower() for name in config.get('exclude_repositories', [])}
    descriptions = config.get('descriptions', {})
    metadata = config.get('project_metadata', {})
    pinned_order = [name.lower() for name in config.get('pinned_order', [])]
    pinned_rank = {name: idx for idx, name in enumerate(pinned_order)}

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

    custom_projects = config.get('custom_contributions', [])
    if not grouped and not custom_projects:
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
        org_badge = info.get('org_badge', '')
        domain = safe_html(info.get('domain', ''))
        project_desc = safe_html(info.get('description', ''))

        stars_url = (
            f'https://img.shields.io/github/stars/{repo}'
            f'?style=flat-square&amp;logo={STAR_LOGO}'
            '&amp;label=Stars&amp;labelColor=17221c&amp;color=243b2c'
        )
        left_blocks = [
            f'<p><strong><a href="{repo_url}">{repo_name}</a></strong>&nbsp;&nbsp;'
            f'<a href="{repo_url}/stargazers"><img src="{stars_url}" height="20" align="absmiddle" alt="{repo_name} Stars" /></a></p>'
        ]

        if org_badge:
            left_blocks.append(
                f'<p><img src="{safe_html(org_badge)}" height="24" align="absmiddle" alt="{org}" /></p>'
            )
        elif org:
            left_blocks.append(f'<p><strong>{org}</strong></p>')
        if domain:
            left_blocks.append(f'<p><code>{domain}</code></p>')
        if project_desc:
            left_blocks.append(f'<p>{project_desc}</p>')

        pr_blocks = []
        for item in prs:
            number = item['number']
            stats = fetch_pr_stats(repo, number, headers)
            rel_diff = diff_svg_relpath(repo, number)
            diff_path = ROOT / rel_diff
            diff_path.write_text(build_diffstat_svg(stats['additions'], stats['deletions']), encoding='utf-8')
            active_diff_files.add(diff_path.name)
            pr_blocks.append(render_pr_block(item, repo, descriptions, rel_diff, stats))

        right_html = '\n<hr/>\n'.join(pr_blocks)
        row_html = (
            '<tr>\n'
            f'<td width="42%" valign="top">\n' + '\n'.join(left_blocks) + '\n</td>\n'
            f'<td width="58%" valign="top">\n{right_html}\n</td>\n'
            '</tr>'
        )
        rows.append((repo.lower(), prs[0]['pull_request']['merged_at'], row_html))

    for proj in custom_projects:
        repo = proj['repo']
        prs = proj.get('prs') or []
        if not prs:
            continue
        repo_name = safe_html(proj.get('display_name') or repo.split('/')[-1])
        repo_url = html.escape(proj['repo_url'], quote=True)
        org = safe_html(proj.get('organization', ''))
        org_badge = proj.get('org_badge', '')
        domain = safe_html(proj.get('domain', ''))
        project_desc = safe_html(proj.get('description', ''))

        badge_url = html.escape(proj.get('badge_url', ''), quote=True)
        badge_href = html.escape(proj.get('badge_href') or proj['repo_url'], quote=True)
        badge_alt = safe_html(proj.get('badge_alt') or repo_name)
        if badge_url:
            title_line = (
                f'<p><strong><a href="{repo_url}">{repo_name}</a></strong>&nbsp;&nbsp;'
                f'<a href="{badge_href}"><img src="{badge_url}" height="20" align="absmiddle" alt="{badge_alt}" /></a></p>'
            )
        else:
            title_line = f'<p><strong><a href="{repo_url}">{repo_name}</a></strong></p>'
        left_blocks = [title_line]
        if org_badge:
            left_blocks.append(
                f'<p><img src="{safe_html(org_badge)}" height="24" align="absmiddle" alt="{org}" /></p>'
            )
        elif org:
            left_blocks.append(f'<p><strong>{org}</strong></p>')
        if domain:
            left_blocks.append(f'<p><code>{domain}</code></p>')
        if project_desc:
            left_blocks.append(f'<p>{project_desc}</p>')

        pr_blocks = []
        for pr in prs:
            number = pr['number']
            stats = {
                'additions': int(pr.get('additions', 0)),
                'deletions': int(pr.get('deletions', 0)),
            }
            rel_diff = diff_svg_relpath(repo, number)
            diff_path = ROOT / rel_diff
            diff_path.write_text(build_diffstat_svg(stats['additions'], stats['deletions']), encoding='utf-8')
            active_diff_files.add(diff_path.name)
            pr_blocks.append(render_pr_block(pr, repo, descriptions, rel_diff, stats))

        right_html = '\n<hr/>\n'.join(pr_blocks)
        row_html = (
            '<tr>\n'
            f'<td width="42%" valign="top">\n' + '\n'.join(left_blocks) + '\n</td>\n'
            f'<td width="58%" valign="top">\n{right_html}\n</td>\n'
            '</tr>'
        )
        rows.append((repo.lower(), prs[0].get('merged_at', ''), row_html))

    for stale in DIFF_DIR.glob('*.svg'):
        if stale.name not in active_diff_files:
            stale.unlink()

    unpinned_rows = sorted(
        (r for r in rows if r[0] not in pinned_rank),
        key=lambda r: r[1],
        reverse=True,
    )
    pinned_rows = sorted(
        (r for r in rows if r[0] in pinned_rank),
        key=lambda r: pinned_rank[r[0]],
    )
    ordered_rows = pinned_rows + unpinned_rows
    body = '\n'.join(row for _, _, row in ordered_rows)
    return (
        '<table>\n'
        '<thead>\n'
        '<tr>\n'
        '<th width="42%" align="left">开源项目与背景 / Upstream Project</th>\n'
        '<th width="58%" align="left">已合并核心贡献 / Merged Contributions</th>\n'
        '</tr>\n'
        '</thead>\n'
        '<tbody>\n'
        f'{body}\n'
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
