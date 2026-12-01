import json
import sys
import time
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.robotparser import RobotFileParser
import xml.etree.ElementTree as ET

# 출력과 파일을 UTF-8로 처리합니다.
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
URL = 'https://news.hada.io/rss/news'
AGENT = 'cnc-collector/1.0 (https://github.com/JuHyeon-05/GDgoc)'
CACHE = Path('.collector_cache')
KST = timezone(timedelta(hours=9))

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

opener = build_opener(NoRedirect)

def request(url):
    # 429는 Retry-After를 지킨 뒤 한 번만 재시도합니다.
    for attempt in range(2):
        try:
            with opener.open(Request(url, headers={'User-Agent': AGENT}), timeout=30) as response:
                return response.read()
        except HTTPError as exc:
            if exc.code in (301, 302, 303, 307, 308):
                target = urljoin(url, exc.headers['Location'])
                if urlsplit(target).netloc not in ('news.hada.io', 'feeds.feedburner.com'):
                    raise RuntimeError('다른 호스트로 이동하여 수집을 중단합니다: ' + target)
                check_robots(target)
                return request(target)
            if exc.code == 429 and attempt == 0:
                value = exc.headers.get('Retry-After')
                if not value:
                    raise RuntimeError('429 응답에 Retry-After가 없어 중단합니다.') from exc
                try:
                    delay = int(value)
                except ValueError:
                    delay = max(0, (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
                time.sleep(max(0, delay))
                continue
            raise

def check_robots(url):
    parts = urlsplit(url)
    robots = CACHE / (parts.netloc + '.robots.txt')
    if not robots.exists():
        robots.write_bytes(request(parts.scheme + '://' + parts.netloc + '/robots.txt'))
    content = robots.read_text(encoding='utf-8')
    if content.lstrip().lower().startswith(('<!doctype html', '<html')):
        raise RuntimeError(parts.netloc + '의 robots.txt가 HTML을 반환해 이용 가능 여부를 확인할 수 없습니다.')
    parser = RobotFileParser()
    parser.parse(content.splitlines())
    if not parser.can_fetch(AGENT, url):
        raise RuntimeError('robots.txt에서 해당 경로를 허용하지 않습니다: ' + url)

def main():
    CACHE.mkdir(exist_ok=True)
    check_robots(URL)
    check_robots('https://feeds.feedburner.com/geeknews-feed')
    saved = CACHE / 'items.json'
    if saved.exists():
        items = json.loads(saved.read_text(encoding='utf-8'))
        previous = Path('collected.json')
        if not previous.exists():
            raise RuntimeError('캐시의 원래 수집 시각을 확인할 수 없습니다.')
        collected_at = json.loads(previous.read_text(encoding='utf-8'))['collected_at']
    else:
        check_robots(URL)
        # 본문과 요약을 저장하지 않고 필요한 필드만 남깁니다.
        root = ET.fromstring(request(URL))
        ns = {'a': 'http://www.w3.org/2005/Atom'}
        entries = []
        for entry in root.findall('a:entry', ns):
            title = entry.findtext('a:title', default='', namespaces=ns).strip()
            link = entry.find('a:link', ns)
            url = link.get('href', '').strip() if link is not None else ''
            date = entry.findtext('a:published', default='', namespaces=ns) or entry.findtext('a:updated', default='', namespaces=ns)
            if not title or not url or not date:
                raise ValueError('피드에 필수 항목이 없습니다.')
            dt = datetime.fromisoformat(date.replace('Z', '+00:00'))
            if dt.tzinfo is None:
                raise ValueError('게시 시각에 시간대가 없습니다.')
            entries.append((dt, title, url))
        entries.sort(key=lambda entry: entry[0], reverse=True)
        items, seen = [], set()
        for dt, title, url in entries:
            if url in seen:
                continue
            seen.add(url)
            date = dt.astimezone(KST).strftime('%Y-%m-%d %H:%M')
            items.append({'title': title, 'detail': '게시 시각: ' + date + ' KST', 'url': url, 'date_kst': date})
            if len(items) == 5:
                break
        if len(items) != 5:
            raise ValueError(f'중복을 제외한 항목이 {len(items)}건으로 5건에 못 미칩니다.')
        collected_at = datetime.now(timezone.utc).isoformat()
        saved.write_text(json.dumps(items, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    result = {'source_id': 'geeknews', 'title': 'GeekNews 최신 개발 뉴스', 'source_name': 'GeekNews', 'source_url': URL, 'license': None, 'collected_at': collected_at, 'items': items}
    text = json.dumps(result, ensure_ascii=False, indent=2)
    Path('collected.json').write_text(text + '\n', encoding='utf-8')
    print(text)

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'수집 실패: {exc}', file=sys.stderr)
        sys.exit(1)
