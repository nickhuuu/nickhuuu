"""Update the profile's selected upstream, merged PR table. No external dependencies."""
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
    return html.escape(' '.join(value.split())).replace('|', '&#124;').replace('[', '&#91;').replace(']', '&#93;').replace('`', '&#96;')


def render(items, config):
    repos = {name.lower(): name for name in config['repositories']}
    descriptions = config.get('descriptions', {})
    labels = config.get('labels', {})
    rows = []
    for item in items:
        repo = item['repository_url'].split('/repos/', 1)[-1]
        if repo.lower() not in repos or not item.get('pull_request', {}).get('merged_at'):
            continue
        repo = repos[repo.lower()]
        url = item['html_url']
        number = item['number']
        label = labels.get(repo, '')
        project = f'**[{safe_text(repo.split("/")[-1])}](https://github.com/{repo})**' + (f'<br>{safe_text(label)}' if label else '')
        desc = safe_text(descriptions.get(f'{repo}#{number}', item['title']))
        rows.append((item['pull_request']['merged_at'], f'| {project} | [![Merged](assets/merged.svg)]({url}) [#{number}]({url})<br>{desc} |'))
    if not rows:
        raise RuntimeError('No matching merged contributions returned; existing table preserved.')
    return '\n'.join(['| Upstream project | Merged contribution |', '| :--- | :--- |'] + [row for _, row in sorted(rows, reverse=True)])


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
