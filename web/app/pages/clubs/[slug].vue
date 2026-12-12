<script setup lang="ts">
import type { Club, EventPage } from '~/types/api'

const PAGE_SIZE = 6

const route = useRoute()
const config = useRuntimeConfig()

const slug = String(route.params.slug)

const { data: club, error } = await useFetch<Club>(`/api/clubs/slug/${slug}`)

if (error.value) {
  throw createError({
    status: error.value.status === 404 ? 404 : 502,
    statusText: error.value.status === 404 ? 'Not Found' : 'Bad Gateway',
    message: error.value.status === 404 ? 'Такого клуба нет' : 'Не удалось загрузить клуб',
    fatal: true,
  })
}

const { data: events } = await useFetch<EventPage>('/api/events', {
  query: { club_id: club.value.id, size: PAGE_SIZE },
})

const description = club.value.description || 'Список мероприятий клуба'

useSeoMeta({
  title: club.value.name,
  description,
  ogTitle: `${club.value.name} · WEB-ОИС`,
  ogDescription: description,
  ogImage: `${config.public.siteUrl}/og-default.png`,
  ogUrl: `${config.public.siteUrl}/clubs/${slug}`,
})
</script>

<template>
  <article class="club">
    <NuxtLink to="/" class="back">← Вся афиша</NuxtLink>
    <h1>{{ club.name }}</h1>
    <p class="club__description">{{ club.description }}</p>

    <p v-if="!events?.items.length" class="empty">У клуба пока нет мероприятий</p>

    <div v-else class="grid">
      <EventCard v-for="event in events.items" :key="event.id" :event="event" />
    </div>
  </article>
</template>