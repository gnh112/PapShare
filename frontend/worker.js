// Cloudflare Worker：静态资源 + 反代隧道 + 边缘缓存
//
// 缓存分层：
// 1) 公开只读 API：/api/wallpapers 等每次都要穿过隧道回源到杭州的 FastAPI，
//    单次 1 秒左右，放到 Cloudflare 边缘缓存几十秒，命中时几十毫秒返回。
// 2) 上传图片：/uploads/ 文件名由时间戳 + UUID 生成，内容长期不变，
//    按路径在边缘缓存一年，避免每次图片请求都穿隧道回源。
// 3) Vite 哈希静态资源：/assets/* 浏览器长期缓存；index.html 每次校验；
//    接口响应继续 no-store，避免列表、标签在浏览器里不更新。

// 只缓存公开只读接口。带登录态、会写库的接口（详情页 + 浏览量、我的收藏、
// 我的上传、审核等）一律不缓存，否则会出现「点赞数不更新」「看到别人的收藏」这类问题。
const CACHE_RULES = [
  { match: (p) => p === '/api/wallpapers', ttl: 45 }, // 壁纸列表
  { match: (p) => p === '/api/wallpapers/tags', ttl: 60 }, // 热门标签，新标签最多延迟 1 分钟
  { match: (p) => /^\/api\/wallpapers\/user\/\d+$/.test(p), ttl: 60 }, // 某作者的作品列表
  { match: (p) => /^\/api\/wallpapers\/\d+\/comments$/.test(p), ttl: 20 }, // 评论列表
]

function cacheTtl(pathname) {
  for (const rule of CACHE_RULES) {
    if (rule.match(pathname)) return rule.ttl
  }
  return 0
}

// 前端会带 _t=时间戳 来绕开浏览器缓存，算缓存键时要把它去掉，
// 这样所有人仍然共用同一份边缘缓存，不会因为参数不同各存一份。
const CACHE_BUSTER_PARAMS = ['_t', '_']

function cacheKey(url) {
  const u = new URL(url.toString())
  for (const name of CACHE_BUSTER_PARAMS) u.searchParams.delete(name)
  return new Request(u.toString(), { method: 'GET' })
}

// 发给浏览器的头：一律禁止浏览器缓存。
// 这个域被 Cloudflare 的 Browser Cache TTL 覆写成了 4 小时，
// 结果首页列表和热门标签在浏览器里会卡住几个小时不更新。
function toClientHeaders(src, cacheState) {
  const headers = new Headers(src)
  headers.delete('expires')
  headers.delete('age')
  headers.delete('last-modified')
  headers.set('cache-control', 'no-store')
  headers.set('x-ps-cache', cacheState)
  return headers
}

const DROP_REQUEST_HEADERS = [
  'host',
  'accept-encoding',
  'cf-connecting-ip',
  'cf-ipcountry',
  'cf-ray',
  'cf-visitor',
]

// 转发到隧道后面的 FastAPI
async function fetchUpstream(request, url, env) {
  const target = new URL(url.pathname + url.search, env.API_ORIGIN)

  const headers = new Headers(request.headers)
  for (const name of DROP_REQUEST_HEADERS) headers.delete(name)

  const init = { method: request.method, headers, redirect: 'manual' }
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    init.body = request.body
  }

  const res = await fetch(target.toString(), init)
  const out = new Headers(res.headers)
  if (url.pathname.startsWith('/uploads/')) {
    // 兜底响应头；正常 GET 请求由上方边缘缓存分支覆盖为一年 immutable
    out.set('cache-control', 'public, max-age=86400')
  }
  out.set('x-ps-proxy', 'worker')
  return new Response(res.body, { status: res.status, headers: out })
}

// 把响应放进边缘缓存，并记录写入时间供「后台刷新」判断
async function putCache(cache, key, res, ttl) {
  const copy = res.clone()
  const headers = new Headers(copy.headers)
  headers.delete('set-cookie')
  headers.set('cache-control', `public, max-age=${ttl}`)
  headers.set('x-ps-stored-at', String(Date.now()))
  await cache.put(
    key,
    new Response(copy.body, { status: copy.status, headers })
  )
}

// 上传文件的响应头：文件名不可变，浏览器与边缘都缓存一年
function uploadHeaders(src, cacheState) {
  const headers = new Headers(src)
  headers.delete('set-cookie')
  headers.set('cache-control', 'public, max-age=31536000, immutable')
  headers.set('x-ps-cache', cacheState)
  return headers
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url)

    // 1) 上传文件：按路径在 Cloudflare 边缘缓存一年，命中后不再穿隧道回源
    if (url.pathname.startsWith('/uploads/') && request.method === 'GET') {
      const cache = caches.default
      const key = new Request(url.origin + url.pathname, { method: 'GET' })

      const hit = await cache.match(key)
      if (hit) {
        return new Response(hit.body, {
          status: hit.status,
          headers: uploadHeaders(hit.headers, 'hit'),
        })
      }

      const fresh = await fetchUpstream(request, url, env)
      if (fresh.status === 200) {
        const copy = fresh.clone()
        ctx.waitUntil(
          cache.put(
            key,
            new Response(copy.body, {
              status: 200,
              headers: uploadHeaders(copy.headers, 'store'),
            })
          )
        )
        return new Response(fresh.body, {
          status: 200,
          headers: uploadHeaders(fresh.headers, 'miss'),
        })
      }

      const headers = new Headers(fresh.headers)
      headers.set('cache-control', 'no-store')
      headers.set('x-ps-cache', 'miss')
      return new Response(fresh.body, { status: fresh.status, headers })
    }

    // 2) 接口与未命中缓存的请求，转发到隧道后面的 FastAPI
    if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/uploads/')) {
      const ttl = request.method === 'GET' ? cacheTtl(url.pathname) : 0
      if (!ttl) return fetchUpstream(request, url, env)

      const cache = caches.default
      const key = cacheKey(url)

      const hit = await cache.match(key)
      if (hit) {
        // 命中：立刻返回缓存，过期前来得及就在后台悄悄刷新
        const storedAt = Number(hit.headers.get('x-ps-stored-at') || 0)
        const age = storedAt ? (Date.now() - storedAt) / 1000 : ttl
        if (age > ttl * 0.7) {
          ctx.waitUntil(
            fetchUpstream(request, url, env).then((fresh) =>
              fresh.status === 200 ? putCache(cache, key, fresh, ttl) : null
            )
          )
        }
        return new Response(hit.body, {
          status: hit.status,
          headers: toClientHeaders(hit.headers, 'hit'),
        })
      }

      // 未命中：回源，顺手写缓存（不阻塞本次响应）
      const fresh = await fetchUpstream(request, url, env)
      if (fresh.status === 200) {
        ctx.waitUntil(putCache(cache, key, fresh, ttl))
      }
      return new Response(fresh.body, {
        status: fresh.status,
        headers: toClientHeaders(fresh.headers, 'miss'),
      })
    }

    // 3) 静态资源：命中就直接返回，缺失就如实 404（不能回退成 HTML）
    const res = await env.ASSETS.fetch(request)
    if (res.status !== 404) {
      const headers = new Headers(res.headers)
      if (url.pathname.startsWith('/assets/')) {
        // Vite 构建产物带内容哈希，可长期缓存
        headers.set('cache-control', 'public, max-age=31536000, immutable')
      } else if (url.pathname === '/' || url.pathname.endsWith('.html')) {
        // 入口 HTML 每次校验，保证发版后拿到新的资源文件
        headers.set('cache-control', 'no-cache')
      }
      return new Response(res.body, { status: res.status, headers })
    }

    // 4) 只有页面导航才回退到 index.html，保证刷新 /search 这类子路由不出 404
    const accept = request.headers.get('accept') || ''
    if (request.method === 'GET' && accept.includes('text/html')) {
      const indexRes = await env.ASSETS.fetch(
        new Request(new URL('/', url).toString(), request)
      )
      const headers = new Headers(indexRes.headers)
      headers.set('cache-control', 'no-cache')
      return new Response(indexRes.body, { status: indexRes.status, headers })
    }
    return res
  },
}