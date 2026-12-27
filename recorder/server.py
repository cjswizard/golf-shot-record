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
OW, OH = int(os.environ.get('OUT_W', 720)), int(os.environ.get('OUT_H', 1280))   # 영상 크기
MAX_BODY = 400_000

_pw = _br = None
_lock = asyncio.Lock()     # 한 서버에서 한 번에 하나씩 녹화
# 화면의 CSS 움직임(나비·글자 등)도 멈춘 시계에 맞춰 넘김
SYNC = "()=>{const v=Date.now();for(const a of document.getAnimations()){if(a._v0==null){a._v0=v;a.pause()}a.currentTime=Math.max(0,v-a._v0)}}"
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
                                      locale='ko-KR', timezone_id='Asia/Seoul', service_workers='block')
            out = os.path.join(tmp, 'out.mp4')
            fps = 30
            enc = await asyncio.create_subprocess_exec(
                'ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(fps), '-c:v', 'mjpeg', '-i', '-',
                '-vf', f'scale={OW}:{OH}:force_original_aspect_ratio=decrease,pad={OW}:{OH}:(ow-iw)/2:(oh-ih)/2',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out,
                stdin=asyncio.subprocess.PIPE)
            try:
                if HOOK:
                    await HOOK(ctx)
                await ctx.add_init_script("try{localStorage.setItem('golfShotMap.v1'," + json.dumps(json.dumps(state)) + ")}catch(e){}")
                pg = await ctx.new_page()
                # 시계를 멈춰 두고 한 장씩 넘기며 찍음 → 서버가 느려도 영상은 늘 매끄러운 초당 30장
                await pg.clock.install()
                await pg.goto(f"{APP}?rec={quote(rid)}&h={hole}", wait_until='domcontentloaded', timeout=20000)
                now = await pg.evaluate("Date.now()")
                await pg.clock.pause_at(now + 300)
                # 지도와 사진이 다 들어올 때까지(실제 시간도 조금씩 흘려 줌) 녹화 화면이 뜨길 기다림
                for _ in range(300):
                    await pg.clock.run_for(100)
                    await asyncio.sleep(0.03)
                    st = await pg.evaluate("window.__recErr||(document.body.classList.contains('recm')?'go':'')")
                    if st:
                        break
                if st != 'go':
                    return bad(req, st or 'timeout', 422)
                for _ in range(8):                 # 위성사진 조각이 들어올 시간
                    await pg.clock.run_for(50)
                    await asyncio.sleep(0.12)
                done_at = None
                for i in range(fps * 60):
                    await pg.clock.run_for(1000 // fps + (1 if i % 3 == 0 else 0))
                    await pg.evaluate(SYNC)
                    jpg = await pg.screenshot(type='jpeg', quality=82)
                    enc.stdin.write(jpg)
                    if i % 15 == 0:
                        await enc.stdin.drain()
                        if done_at is None and await pg.evaluate("!!window.__recDone"):
                            done_at = i
                    if done_at is not None and i >= done_at + 8:
                        break
            finally:
                await ctx.close()
                if enc.stdin and not enc.stdin.is_closing():
                    enc.stdin.close()
            if await enc.wait() or not os.path.exists(out):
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
