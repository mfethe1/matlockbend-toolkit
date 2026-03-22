import { beforeEach, describe, expect, it, vi } from 'vitest'

const { queryMock } = vi.hoisted(() => ({
  queryMock: vi.fn(),
}))

vi.mock('@/lib/db', () => ({
  default: {
    query: queryMock,
  },
}))

import { getUploadSummary, redactEmail, redactFileName } from '@/lib/upload-audit'

describe('upload audit redaction', () => {
  beforeEach(() => {
    queryMock.mockReset()
  })

  it('redacts email and file name helpers', () => {
    expect(redactEmail('michael@example.com')).toBe('m***@example.com')
    expect(redactEmail(null)).toBeNull()

    expect(redactFileName('plans-final-v3.pdf')).toBe('[redacted].pdf')
    expect(redactFileName('noext')).toBe('[redacted-file]')
  })

  it('returns redacted recent rows from summary', async () => {
    queryMock
      .mockResolvedValueOnce({ rows: [] })
      .mockResolvedValueOnce({ rows: [{ uploads: 1, unique_uploaders: 1 }] })
      .mockResolvedValueOnce({
        rows: [
          {
            id: 'u1',
            estimate_id: 'e1',
            user_email: 'owner@example.com',
            file_name: 'sensitive-site-plan.pdf',
            storage_provider: 'r2',
            created_at: '2026-03-05T12:00:00Z',
          },
        ],
      })

    const result = await getUploadSummary(24)

    expect(result.uploads).toBe(1)
    expect(result.recent[0]).toMatchObject({
      user_email: 'o***@example.com',
      file_name: '[redacted].pdf',
    })
  })
})
