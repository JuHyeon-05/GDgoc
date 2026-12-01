import argparse
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, build_opener, HTTPRedirectHandler

# 실행 위치와 관계없이 프로젝트의 파일을 사용합니다.
ROOT = Path(__file__).resolve().parent
LICENSES = {
    'CC BY-SA 4.0': 'https://creativecommons.org/licenses/by-sa/4.0/',
    'CC BY-SA 3.0': 'https://creativecommons.org/licenses/by-sa/3.0/',
}

def make_payload(data):
    # 출처와 항목의 필수 정보를 확인합니다.
    for key in ('title', 'source_name', 'source_url'):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError('제목 또는 출처 정보가 없습니다.')
    items = data.get('items')
    if not isinstance(items, list) or len(items) != 5:
        raise ValueError('수집 항목이 정확히 5건이어야 합니다.')
    source = f"출처: {data['source_name']} · {data['source_url']}"
    license_name = data.get('license')
    if 'license' not in data:
        raise ValueError('라이선스 정보가 없습니다.')
    if license_name is not None:
        if license_name not in LICENSES:
            raise ValueError('지원하지 않는 라이선스입니다.')
        source += f'\n데이터 가공 · {license_name} · {LICENSES[license_name]}'
    fields = []
    for item in items:
        if not isinstance(item, dict) or any(not isinstance(item.get(k), str) or not item[k].strip() for k in ('title', 'detail', 'url')):
            raise ValueError('항목에 필수 정보가 없습니다.')
        if urlparse(item['url']).scheme not in ('http', 'https'):
            raise ValueError('항목 링크 형식이 올바르지 않습니다.')
        fields.append({'name': item['title'], 'value': item['detail'] + '\n' + item['url'], 'inline': False})
    embed = {'title': data['title'], 'fields': fields, 'footer': {'text': source}}
    # Discord의 표시 제한을 넘으면 잘라내지 않고 전송을 중단합니다.
    if len(embed['title']) > 256 or len(source) > 2048 or any(len(f['name']) > 256 or len(f['value']) > 1024 for f in fields):
        raise ValueError('Discord Embed 글자 수 제한을 초과했습니다.')
    if len(embed['title']) + len(source) + sum(len(f['name']) + len(f['value']) for f in fields) > 6000:
        raise ValueError('Discord Embed 전체 글자 수 제한을 초과했습니다.')
    payload = {'embeds': [embed], 'allowed_mentions': {'parse': []}}
    if len(payload['embeds']) != 1 or len(fields) != len(items) or any(f['inline'] is not False for f in fields):
        raise ValueError('메시지 구성이 올바르지 않습니다.')
    return payload

def webhook_url():
    # .env가 있으면 그 파일만 읽고, 없을 때만 환경 변수를 사용합니다.
    env_file = ROOT / '.env'
    if env_file.exists():
        for line in env_file.read_text(encoding='utf-8-sig').splitlines():
            key, sep, value = line.partition('=')
            if sep and key.strip() == 'DISCORD_WEBHOOK_URL':
                return value.strip().strip('"\'')
        return ''
    return os.environ.get('DISCORD_WEBHOOK_URL', '').strip()

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def send(payload, url):
    # 주소와 예외 내용을 출력하지 않고 전송은 한 번만 시도합니다.
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.hostname not in ('discord.com', 'discordapp.com') or not parsed.path.startswith('/api/webhooks/'):
        print('웹후크 주소 형식이 올바르지 않습니다. .env를 확인해 주세요.', file=sys.stderr)
        return 1
    request = Request(url, data=json.dumps(payload, ensure_ascii=False).encode('utf-8'), headers={'Content-Type': 'application/json', 'User-Agent': 'cnc-discord-notifier/1.0'}, method='POST')
    try:
        with build_opener(NoRedirect).open(request, timeout=30) as response:
            if 200 <= response.status < 300:
                print(f'전송 요청 성공 (HTTP {response.status}). Discord 채널에서 표시를 확인해 주세요.')
                return 0
    except HTTPError as exc:
        if exc.code in (401, 404):
            print(f'전송 실패 (HTTP {exc.code}). 새 웹후크를 만들어 설정해 주세요.', file=sys.stderr)
        elif exc.code == 429:
            wait = exc.headers.get('Retry-After', '')
            try:
                seconds = float(wait)
                wait_text = f'{seconds:g}초' if 0 <= seconds < 86400 else '서버가 정한 시간'
            except ValueError:
                wait_text = '서버가 정한 시간'
            print(f'전송 제한 (HTTP 429). {wait_text} 후 직접 다시 시도하세요. 자동 재전송하지 않습니다.', file=sys.stderr)
        else:
            print(f'전송 실패 (HTTP {exc.code}). 자동 재전송하지 않습니다.', file=sys.stderr)
        return 1
    except (URLError, OSError, TimeoutError):
        print('전송 결과를 확인할 수 없습니다. 채널을 확인하세요. 자동 재전송하지 않습니다.', file=sys.stderr)
        return 1
    print('전송 결과를 확인할 수 없습니다. 자동 재전송하지 않습니다.', file=sys.stderr)
    return 1

def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='Discord 알림 미리보기 및 전송')
    parser.add_argument('--send', action='store_true', help='미리보기 대신 실제 전송')
    args = parser.parse_args()
    try:
        data = json.loads((ROOT / 'collected.json').read_text(encoding='utf-8'))
        payload = make_payload(data)
        if not args.send:
            print('미리보기 (전송하지 않음):')
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0
        url = webhook_url()
        if not url:
            print('웹후크가 설정되지 않았습니다. .env에 DISCORD_WEBHOOK_URL을 넣어 주세요.', file=sys.stderr)
            return 1
        return send(payload, url)
    except (ValueError, KeyError, TypeError, OSError):
        print('메시지 준비 실패: 입력 파일과 필수 항목을 확인해 주세요.', file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
