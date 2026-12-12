import type { User } from '~/types/api'

export function canManage(user: User | null, clubId: number): boolean {
  if (!user) return false
  return user.role === 'admin' || (user.role === 'organizer' && user.clubs.some(c => c.id === clubId))
}
