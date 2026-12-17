import type { H3Event } from 'h3'

export default defineEventHandler(async (event: H3Event) => {
    const { apiInternalUrl } = useRuntimeConfig(event)
    const controller = new AbortController()
    event.node.res.on('close', () => controller.abort())

    const response = await fetch(`${apiInternalUrl}/api/live/${event.context.params?.path ?? ''}`, {
        headers: { cookie: getRequestHeader(event, 'cookie') ?? '' },
        signal: controller.signal,
    })

    setResponseStatus(event, response.status)
    setHeader(event, 'content-type', 'text/event-stream')
    return sendStream(event, response.body)
})