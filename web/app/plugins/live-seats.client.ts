import type { SeatsUpdate } from '~/types/api'

export default defineNuxtPlugin(() => {
  const live = useLive()

  const put = (item: SeatsUpdate) => {
    live.value.seats[item.event_id] = item.free_seats
    live.value.status[item.event_id] = item.status
  }

  useLiveStream('/bff/live/seats', {
    snapshot: (items: SeatsUpdate[]) => items.forEach(put),
    seats: put,
  })
})