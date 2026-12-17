import type { MaybeRefOrGetter } from 'vue'
import type { EventItem } from '~/types/api'

export interface LiveState {
  seats: Record<number, number>
  status: Record<number, string>
  viewers: Record<number, number>
  online: boolean
}

export const useLive = () => useState<LiveState>('live', () => ({
  seats: {},
  status: {},
  viewers: {},
  online: false,
}))

export function useLiveStatus(event: MaybeRefOrGetter<Pick<EventItem, 'id' | 'status'>>) {
  const live = useLive()
  return computed(() => {
    const { id, status } = toValue(event)
    return live.value.status[id] ?? status
  })
}

export function useFreeSeats(event: MaybeRefOrGetter<Pick<EventItem, 'id' | 'free_seats' | 'status'>>) {
  const live = useLive()
  const status = useLiveStatus(event)
  return computed(() => {
    const { id, free_seats } = toValue(event)
    if (status.value !== 'published') return 0
    return live.value.seats[id] ?? free_seats
  })
}

export function useViewers(event: MaybeRefOrGetter<Pick<EventItem, 'id'>>) {
  const live = useLive()
  return computed(() => live.value.viewers[toValue(event).id] ?? 0)
}