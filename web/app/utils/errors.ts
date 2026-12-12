export function apiErrorMessage(error: unknown): string {
    const detail = (error as { data?: { detail?: unknown } } | null)?.data?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
        return detail
            .map(item => String((item as { msg?: string }).msg ?? '').replace(/^Value error, /, ''))
            .join('; ')
    }
    return 'Не удалось связаться с сервером. Попробуйте ещё раз.'
}

export function fieldErrors(error: unknown): Record<string, string> {
    const e = error as { status?: number, data?: { detail?: unknown } } | null
    const detail = e?.data?.detail
    const found: Record<string, string> = {}

    if (Array.isArray(detail)) {
        for (const item of detail as { loc?: (string | number)[], type?: string, msg?: string }[]) {
            const field = String(item.loc?.at(-1) ?? '')
            if (field === 'email') found.email = 'Проверьте адрес почты'
            else if (field === 'password') found.password = 'Пароль — не короче 15 символов'
            else if (field === 'full_name') found.full_name = 'Имя — не короче 2 символов'
        }
    }
    else if (e?.status === 409 && typeof detail === 'string') {
        found.email = detail
    }

    return found
}
