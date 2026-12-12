<script setup lang="ts">
import { fieldErrors } from '~/utils/errors'
import type { User } from '~/types/api'

const route = useRoute()
const user = useUser()

const form = reactive({
  full_name: '',
  email: '',
  password: '',
})
const errors = reactive({ full_name: '', email: '', password: '', general: '' })
const pending = ref(false)

const next = computed(() => {
  const value = String(route.query.next ?? '/')
  return value.startsWith('/') && !value.startsWith('//') && !value.startsWith('/\\') ? value : '/'
})

async function submit() {
  for (const key of Object.keys(errors)) errors[key] = ''
  pending.value = true
  try {
    user.value = await $fetch<User>('/bff/register', {
      method: 'POST',
      body: { full_name: form.full_name, email: form.email, password: form.password },
    })
    await navigateTo(next.value)
  }
  catch (e) {
    const found = fieldErrors(e)
    for (const [field, text] of Object.entries(found)) errors[field] = text
    if (!Object.keys(found).length) errors.general = apiErrorMessage(e)
  }
  finally {
    pending.value = false
  }
}

useSeoMeta({ title: 'Регистрация', robots: 'noindex' })
</script>

<template>
  <form class="form" @submit.prevent="submit">
    <h1>Регистрация</h1>

    <label class="field">
      <span>Имя</span>
      <input v-model.trim="form.full_name" required minlength="2" maxlength="200" autocomplete="name">
      <span v-if="errors.full_name" class="field__error" role="alert">{{ errors.full_name }}</span>
    </label>

    <label class="field">
      <span>Email</span>
      <input v-model.trim="form.email" type="email" required maxlength="128" autocomplete="email">
      <span v-if="errors.email" class="field__error" role="alert">{{ errors.email }}</span>
    </label>

    <label class="field">
      <span>Пароль</span>
      <input v-model="form.password" type="password" required minlength="15" maxlength="128" autocomplete="new-password">
      <span class="field__hint">Не короче 15 символов</span>
      <span v-if="errors.password" class="field__error" role="alert">{{ errors.password }}</span>
    </label>

    <p v-if="errors.general" class="form__error" role="alert">{{ errors.general }}</p>

    <button class="button" :disabled="pending">{{ pending ? 'Создаём аккаунт…' : 'Зарегистрироваться' }}</button>

    <p class="form__hint">
      Уже есть аккаунт? <NuxtLink :to="{ path: '/login', query: route.query.next ? { next: next } : {} }">Войти</NuxtLink>
    </p>
  </form>
</template>
