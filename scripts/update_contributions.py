"""Refresh selected, merged upstream contributions; preserve README on API failure."""
import html
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / 'README.md'
CONFIG = ROOT / 'scripts' / 'contributions.json'
START = '<!-- contributions:start -->'
END = '<!-- contributions:end -->'


def fetch_merged(username):
    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    headers = {
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': 'profile-contributions',
    }
    if token:
        headers['Authorization'] = f'Bearer {token}'
    all_items = []
    for page in range(1, 11):
        query = urllib.parse.urlencode({
            'q': f'is:pr is:merged author:{username}',
            'sort': 'updated',
            'order': 'desc',
            'per_page': 100,
            'page': page,
        })
        req = urllib.request.Request('https://api.github.com/search/issues?' + query, headers=headers)
        with urllib.request.urlopen(req, timeout=45) as response:
            data = json.load(response)
        if data.get('incomplete_results') or data.get('total_count', 0) > 1000:
            raise RuntimeError('Incomplete GitHub search; existing contribution list preserved.')
        all_items.extend(data['items'])
        if len(all_items) >= data['total_count']:
            return all_items
    raise RuntimeError('Search did not finish; existing contribution list preserved.')


def safe_html(value):
    return html.escape(' '.join(value.split()), quote=True)


def format_pr_description(raw_text):
    cleaned = ' '.join(raw_text.split())
    if '：' in cleaned:
        title, detail = cleaned.split('：', 1)
        return f'<strong>{html.escape(title, quote=True)}</strong>：{html.escape(detail, quote=True)}'
    return html.escape(cleaned, quote=True)


def render(items, config):
    repos = {name.lower(): name for name in config['repositories']}
    descriptions = config.get('descriptions', {})
    metadata = config.get('project_metadata', {})
    grouped = {}
    for item in items:
        repo = item['repository_url'].split('/repos/', 1)[-1]
        merged_at = item.get('pull_request', {}).get('merged_at')
        if repo.lower() not in repos or not merged_at:
            continue
        repo = repos[repo.lower()]
        grouped.setdefault(repo, {})[item['number']] = item
    if not grouped:
        raise RuntimeError('No matching merged contributions returned; existing table preserved.')

    rows = []
    for repo, by_number in grouped.items():
        prs = sorted(
            by_number.values(),
            key=lambda item: (item['pull_request']['merged_at'], item['number']),
            reverse=True,
        )
        info = metadata.get(repo, {})
        repo_name = safe_html(info.get('display_name') or repo.split('/')[-1])
        repo_url = f'https://github.com/{repo}'
        org = safe_html(info.get('organization', ''))
        org_badge = info.get('org_badge', '')
        domain = safe_html(info.get('domain', ''))
        project_desc = safe_html(info.get('description', ''))

        star_logo = (
            'data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxNiAxNiIgZmlsbD0iI2ZmZDY0NiI%2BPHBhdGggZD0iTTggLjI1YS43NS43NSAwIDAgMSAuNjczLjQxOGwxLjg4MiAzLjgxNSA0LjIxLjYxMmEuNzUuNzUgMCAwIDEgLjQxNiAxLjI3OWwtMy4wNDYgMi45Ny43MTkgNC4xOTJhLjc1Ljc1IDAgMCAxLTEuMDg4Ljc5MUw4IDEyLjM0N2wtMy43NjYgMS45OGEuNzUuNzUgMCAwIDEtMS4wODgtLjc5bC43Mi00LjE5NEwuODE4IDYuMzc0YS43NS43NSAwIDAgMSAuNDE2LTEuMjhsNC4yMS0uNjExTDcuMzI3LjY2OEEuNzUuNzUgMCAwIDEgOCAuMjVaIi8%2BPC9zdmc%2B'
        )
        stars_url = (
            f'https://img.shields.io/github/stars/{repo}'
            f'?style=flat-square&amp;logo={star_logo}'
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

        pr_count_label = f'{len(prs)} Merged PR' + ('s' if len(prs) != 1 else '')
        right_header = (
            '<p><img src="assets/portfolio/ui/badge-merged.svg" height="20" align="absmiddle" alt="Merged" />'
            f'&nbsp;&nbsp;<strong>{pr_count_label}</strong></p>'
        )

        pr_items = []
        for item in prs:
            number = item['number']
            url = html.escape(item['html_url'], quote=True)
            pr_badge_url = (
                f'https://img.shields.io/badge/PR-%23{number}-243b2c'
                '?style=flat-square&amp;logo=git&amp;logoColor=d6fc68&amp;labelColor=17221c'
            )
            desc_html = format_pr_description(descriptions.get(f'{repo}#{number}', item['title']))
            pr_items.append(
                '  <li>'
                f'<a href="{url}"><img src="{pr_badge_url}" height="20" align="absmiddle" alt="PR #{number}" /></a> '
                f'{desc_html}'
                '</li>'
            )

        right_html = right_header + '\n<ul>\n' + '\n'.join(pr_items) + '\n</ul>'
        row_html = (
            '<tr>\n'
            f'<td width="42%" valign="top">\n' + '\n'.join(left_blocks) + '\n</td>\n'
            f'<td width="58%" valign="top">\n{right_html}\n</td>\n'
            '</tr>'
        )
        rows.append((prs[0]['pull_request']['merged_at'], row_html))

    body = '\n'.join(row for _, row in sorted(rows, reverse=True))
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
    block = render(fetch_merged(config['username']), config)
    updated = original[:original.index(START)] + START + '\n' + block + '\n' + original[original.index(END):]
    if updated != original:
        README.write_text(updated, encoding='utf-8')


if __name__ == '__main__':
    main()
