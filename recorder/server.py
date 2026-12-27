"""골프차곡 녹화 서버
앱(?rec=라운드&h=홀)을 화면 없는 브라우저로 열어 카카오 지도 위 샷 재생을 그대로 녹화하고,
mp4로 바꿔 돌려준 뒤 아무것도 남기지 않고 지운다. (카카오 로고가 보이는 화면을 그대로 녹화)
"""
import asyncio, json, os, shutil, tempfile, time
from urllib.parse import quote
from aiohttp import web
from playwright.async_api import async_playwright

APP = os.environ.get('APP_URL', 'https://cjswizard.github.io/golf-shot-record/')
ALLOW = os.environ.get('ALLOW_ORIGIN', 'https://cjswizard.github.io')
VW, VH = 405, 720          # 폰 화면 크기(CSS 픽셀)
OW, OH = 720, 1280         # 영상 크기
MAX_BODY = 400_000

_pw = _br = None
_lock = asyncio.Lock()     # 한 서버에서 한 번에 하나씩 녹화
HOOK = None                # 시험용: 브라우저 요청을 가로채는 함수


async def browser():
    global _pw, _br
    if _br and _br.is_connected():
        return _br
    _pw = _pw or await async_playwright().start()
    _br = await _pw.chromium.launch(args=['--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage'])
    return _br


def cors(resp, req):
    o = req.headers.get('Origin', '')
    if ALLOW == '*' or o == ALLOW:
        resp.headers['Access-Control-Allow-Origin'] = o or '*'
        resp.headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
        resp.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        resp.headers['Access-Control-Expose-Headers'] = 'X-Rec-Seconds'
        resp.headers['Access-Control-Max-Age'] = '86400'
    return resp


async def options(req):
    return cors(web.Response(status=204), req)


async def health(req):
    return web.Response(text='ok')


def bad(req, msg, code=400):
    return cors(web.json_response({'error': msg}, status=code), req)


async def record(req):
    if ALLOW != '*' and req.headers.get('Origin') != ALLOW:
        return bad(req, 'origin', 403)
    if (req.content_length or 0) > MAX_BODY:
        return bad(req, 'too large', 413)
    try:
        body = await req.json()
        state, rid, hole = body['state'], str(body['round']), int(body['hole'])
        assert isinstance(state, dict) and isinstance(state.get('rounds'), list) and 1 <= len(state['rounds']) <= 6
        assert 1 <= hole <= 27 and len(rid) < 80
    except Exception:
        return bad(req, 'bad request')
    if _lock.locked():
        return bad(req, 'busy', 429)
    async with _lock:
        tmp = tempfile.mkdtemp()
        t_all = time.monotonic()
        try:
            b = await browser()
            ctx = await b.new_context(viewport={'width': VW, 'height': VH}, device_scale_factor=OW / VW,
                                      record_video_dir=tmp, record_video_size={'width': OW, 'height': OH},
                                      locale='ko-KR', timezone_id='Asia/Seoul', service_workers='block')
            try:
                if HOOK:
                    await HOOK(ctx)
                await ctx.add_init_script("try{localStorage.setItem('golfShotMap.v1'," + json.dumps(json.dumps(state)) + ")}catch(e){}")
                pg = await ctx.new_page()
                t0 = time.monotonic()
                await pg.goto(f"{APP}?rec={quote(rid)}&h={hole}", wait_until='domcontentloaded', timeout=20000)
                await pg.wait_for_function("window.__recStart||window.__recErr", timeout=25000)
                err = await pg.evaluate("window.__recErr||''")
                if err:
                    return bad(req, err, 422)
                ts = time.monotonic() - t0
                await pg.wait_for_function("window.__recDone", timeout=60000, polling=200)
                te = time.monotonic() - t0
                vpath = await pg.video.path()
            finally:
                await ctx.close()
            out = os.path.join(tmp, 'out.mp4')
            start = max(0.0, ts - 0.7)
            p = await asyncio.create_subprocess_exec(
                'ffmpeg', '-v', 'error', '-y', '-ss', f'{start:.2f}', '-i', vpath, '-t', f'{te - start + 0.2:.2f}',
                '-vf', 'fps=30', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23',
                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out)
            if await p.wait() or not os.path.exists(out):
                return bad(req, 'encode', 500)
            with open(out, 'rb') as f:
                data = f.read()
            return cors(web.Response(body=data, content_type='video/mp4',
                                     headers={'X-Rec-Seconds': f'{time.monotonic() - t_all:.1f}'}), req)
        except Exception as e:
            return bad(req, f'record failed: {type(e).__name__}', 500)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


def make_app():
    app = web.Application(client_max_size=MAX_BODY)
    app.router.add_get('/', health)
    app.router.add_post('/record', record)
    app.router.add_route('OPTIONS', '/record', options)
    return app


if __name__ == '__main__':
    web.run_app(make_app(), port=int(os.environ.get('PORT', 8080)))
