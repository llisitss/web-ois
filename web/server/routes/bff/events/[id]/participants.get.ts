import type { Participant } from '~/types/api'

export default defineEventHandler(async (event) => {
    const answer = await callApi<Participant[]>(event, `/api/events/${idParam(event)}/registrations`)
    setResponseStatus(event, answer.status)
    if (!Array.isArray(answer.data)) return answer.data
    return answer.data.map(p => ({ user_id: p.user_id, full_name: p.full_name, created_at: p.created_at }))
})
