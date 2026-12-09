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
    headers = {'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'profile-contributions'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    all_items = []
    for page in range(1, 11):
        query = urllib.parse.urlencode({'q': f'is:pr is:merged author:{username}', 'sort': 'updated', 'order': 'desc', 'per_page': 100, 'page': page})
        req = urllib.request.Request('https://api.github.com/search/issues?' + query, headers=headers)
        with urllib.request.urlopen(req, timeout=45) as response:
            data = json.load(response)
        if data.get('incomplete_results') or data.get('total_count', 0) > 1000:
            raise RuntimeError('Incomplete GitHub search; existing contribution list preserved.')
        all_items.extend(data['items'])
        if len(all_items) >= data['total_count']:
            return all_items
    raise RuntimeError('Search did not finish; existing contribution list preserved.')


def safe_text(value):
    return html.escape(' '.join(value.split())).replace('|', '&#124;').replace('[', '&#91;').replace(']', '&#93;').replace('`', '&#96;').replace('*', '&#42;')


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
        prs = sorted(by_number.values(), key=lambda item: (item['pull_request']['merged_at'], item['number']), reverse=True)
        project = f'**[{safe_text(repo.split("/")[-1])}](https://github.com/{repo})**'
        info = metadata.get(repo, {})
        for key in ('organization', 'domain', 'description'):
            if info.get(key):
                value = safe_text(info[key])
                project += '<br>' + (f'**{value}**' if key == 'organization' else value)
        lines = [f'![Merged](assets/merged.svg) **{len(prs)} merged PR' + ('s**' if len(prs) != 1 else '**')]
        for item in prs:
            number = item['number']
            url = item['html_url']
            desc = safe_text(descriptions.get(f'{repo}#{number}', item['title']))
            lines.append(f'**[#{number}]({url})** — {desc}')
        rows.append((prs[0]['pull_request']['merged_at'], '| ' + project + ' | ' + '<br><br>'.join(lines) + ' |'))
    return '\n'.join(['| 开源项目 / Project | 我的贡献 / Contributions |', '| :--- | :--- |'] + [row for _, row in sorted(rows, reverse=True)])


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
