import type { MaybeRefOrGetter } from 'vue'

const HIDDEN_TIMEOUT = 60_000

export function useLiveStream(url: MaybeRefOrGetter<string>, events: Record<string, (data: any) => void>) {
  if (!import.meta.client) return

  const live = useLive()

  let source: EventSource | undefined
  let hiddenTimer: ReturnType<typeof setTimeout> | undefined

  function open() {
    source = new EventSource(toValue(url))
    live.value.online = source.readyState === EventSource.OPEN
    source.onopen = () => (live.value.online = true)
    source.onerror = () => (live.value.online = source?.readyState === EventSource.OPEN)
    for (const [name, handle] of Object.entries(events)) {
      source.addEventListener(name, (message: MessageEvent) => {
        live.value.online = source?.readyState === EventSource.OPEN
        handle(JSON.parse(message.data))
      })
    }
  }

  function close() {
    clearTimeout(hiddenTimer)
    source?.close()
    source = undefined
    live.value.online = false
  }

  function onVisibilityChange() {
    if (document.visibilityState === 'hidden') {
      hiddenTimer = setTimeout(() => {
        if (document.visibilityState === 'hidden') close()
      }, HIDDEN_TIMEOUT)
    }
    else {
      clearTimeout(hiddenTimer)
      if (!source) open()
    }
  }

  open()
  document.addEventListener('visibilitychange', onVisibilityChange)

  onScopeDispose(() => {
    document.removeEventListener('visibilitychange', onVisibilityChange)
    close()
  })
}