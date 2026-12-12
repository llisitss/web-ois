<script setup lang="ts">
import { canManage } from '~/utils/access'
import type { Club, EventItem, Room } from '~/types/api'

definePageMeta({ middleware: 'organizer' })
useSeoMeta({ title: 'Изменение мероприятия', robots: 'noindex' })

const route = useRoute()
const user = useUser()

const { data: event, error } = await useFetch<EventItem>(() => `/api/events/${route.params.id}`)

if (error.value) {
  const notFound = error.value.status === 404 || error.value.status === 422
  throw createError({
    status: notFound ? 404 : 502,
    statusText: notFound ? 'Not Found' : 'Bad Gateway',
    message: notFound ? 'Такого мероприятия нет' : 'Не удалось загрузить мероприятие',
    fatal: true,
  })
}

if (!canManage(user.value, event.value!.club_id)) {
  throw createError({ status: 403, statusText: 'Forbidden', message: 'Изменять мероприятия могут только организаторы его клуба', fatal: true })
}

const { data: options } = await useFetch<{ clubs: Club[], rooms: Room[] }>('/bff/event-form')
</script>

<template>
  <EventForm :clubs="options?.clubs ?? []" :rooms="options?.rooms ?? []" :event="event" />
</template>
