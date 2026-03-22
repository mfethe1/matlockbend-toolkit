export function parseCsvSet(value?: string): Set<string> {
  return new Set(
    (value ?? '')
      .split(',')
      .map((item) => item.trim().toLowerCase())
      .filter(Boolean),
  )
}

export function getAdminEmails(): Set<string> {
  const combined = [process.env.ADMIN_EMAILS, process.env.UPLOAD_METRICS_ADMIN_EMAILS]
    .filter(Boolean)
    .join(',')

  return parseCsvSet(combined)
}

export function getAdminUserIds(): Set<string> {
  const combined = [process.env.ADMIN_USER_IDS, process.env.UPLOAD_METRICS_ADMIN_USER_IDS]
    .filter(Boolean)
    .join(',')

  return parseCsvSet(combined)
}

export function isAllowedAdmin(user: { id?: string | null; email?: string | null }): boolean {
  const adminsByEmail = getAdminEmails()
  const adminsById = getAdminUserIds()

  if (adminsByEmail.size === 0 && adminsById.size === 0) return false

  const userId = user.id?.toLowerCase()
  const userEmail = user.email?.toLowerCase()

  if (userId && adminsById.has(userId)) return true
  if (userEmail && adminsByEmail.has(userEmail)) return true

  return false
}
