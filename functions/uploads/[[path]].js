const ORIGIN = 'https://api.papershare.cc.cd'

export async function onRequest({ request }) {
  const url = new URL(request.url)
  const target = new URL(url.pathname + url.search, ORIGIN)

  const headers = new Headers(request.headers)
  headers.delete('host')
  headers.delete('accept-encoding')
  headers.delete('cf-connecting-ip')
  headers.delete('cf-ipcountry')
  headers.delete('cf-ray')
  headers.delete('cf-visitor')

  const res = await fetch(target.toString(), {
    method: request.method,
    headers,
    redirect: 'manual',
  })

  const out = new Headers(res.headers)
  out.set('cache-control', 'public, max-age=86400')
  return new Response(res.body, { status: res.status, headers: out })
}
