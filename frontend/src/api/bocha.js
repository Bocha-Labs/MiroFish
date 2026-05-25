import { requestWithRetry } from './index'
import service from './index'

/**
 * 博查网页搜索
 * summary 固定为 true，由后端强制开启
 */
export function searchBochaWeb(data) {
  return requestWithRetry(() =>
    service({
      url: '/api/bocha/search',
      method: 'post',
      data
    })
  )
}
