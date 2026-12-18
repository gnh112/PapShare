// 上传前压缩：弱网下传 4MB 原图经常超过 axios 超时，压到长边 2560 / JPEG 0.9
// 通常 4MB → 0.6~1MB，上传时间降到几秒；详情页看到的仍然是这张图，肉眼无差别。

const DEFAULT_THRESHOLD = 1.5 * 1024 * 1024 // 小于 1.5MB 不压
const DEFAULT_MAX_SIDE = 2560
const DEFAULT_QUALITY = 0.9

export function needsCompress(file, threshold = DEFAULT_THRESHOLD) {
  return !!file && file.type?.startsWith('image/') && file.type !== 'image/gif' && file.size > threshold
}

export async function compressImage(
  file,
  { maxSide = DEFAULT_MAX_SIDE, quality = DEFAULT_QUALITY, threshold = DEFAULT_THRESHOLD } = {}
) {
  if (!needsCompress(file, threshold)) return file

  try {
    const bitmap = await createImageBitmap(file)
    const scale = Math.min(1, maxSide / Math.max(bitmap.width, bitmap.height))
    const width = Math.max(1, Math.round(bitmap.width * scale))
    const height = Math.max(1, Math.round(bitmap.height * scale))

    const canvas = document.createElement('canvas')
    canvas.width = width
    canvas.height = height
    const ctx = canvas.getContext('2d')
    // PNG 透明区域铺白底，避免转 JPEG 后变黑
    ctx.fillStyle = '#fff'
    ctx.fillRect(0, 0, width, height)
    ctx.drawImage(bitmap, 0, 0, width, height)
    bitmap.close?.()

    const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', quality))
    if (!blob || blob.size >= file.size) return file

    const name = file.name.replace(/\.[^.]+$/, '') + '.jpg'
    return new File([blob], name, { type: 'image/jpeg', lastModified: Date.now() })
  } catch (e) {
    // 浏览器不支持 createImageBitmap 或解码失败，就按原图上传
    return file
  }
}
