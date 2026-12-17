export default {
  async fetch(request, env) {
    const url = new URL(request.url)

    // 1) 接口与上传的文件，转发到隧道后面的 FastAPI
    if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/uploads/')) {
      const target = new URL(url.pathname + url.search, env.API_ORIGIN)

      const headers = new Headers(request.headers)
      headers.delete('host')
      headers.delete('accept-encoding')
      headers.delete('cf-connecting-ip')
      headers.delete('cf-ipcountry')
      headers.delete('cf-ray')
      headers.delete('cf-visitor')

      const init = { method: request.method, headers, redirect: 'manual' }
      if (request.method !== 'GET' && request.method !== 'HEAD') {
        init.body = request.body
      }

      const res = await fetch(target.toString(), init)
      const out = new Headers(res.headers)
      if (url.pathname.startsWith('/uploads/')) {
        out.set('cache-control', 'public, max-age=86400')
      }
      out.set('x-ps-proxy', 'worker')
      return new Response(res.body, { status: res.status, headers: out })
    }

    // 2) 其余请求交给静态资源，找不到按 SPA 规则回退 index.html
    return env.ASSETS.fetch(request)
  }
}
