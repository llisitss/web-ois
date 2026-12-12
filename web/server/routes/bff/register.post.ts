export default defineEventHandler(async (event) => {
    const body = await readBody(event)

    const created = await callApi(event, '/api/auth/register', { method: 'POST', body })
        .catch(() => ({ status: 502, data: null }))

    if (created.status !== 201) {
        setResponseStatus(event, created.status)
        return created.data
    }

    const logged = await callApi(event, '/api/auth/login', {
        method: 'POST',
        body: { email: body.email, password: body.password },
    }).catch(() => ({ status: 502, data: null }))

    setResponseStatus(event, logged.status)
    if (logged.status !== 201) {
        return { detail: 'Аккаунт создан, но вход не получился. Войдите на странице входа.' }
    }

    return logged.data
})
