import { describe, expect, it } from 'vitest'

import { applyProjectFilters, groupProjectsByKanbanState } from '../src/lib/project-management/filters'
import { MOCK_PROJECTS } from '../src/lib/project-management/mock-projects'

describe('project management dashboard filters', () => {
  it('filters by kanban status', () => {
    const results = applyProjectFilters(MOCK_PROJECTS, { status: 'Review' })
    expect(results).toHaveLength(1)
    expect(results[0].status).toBe('Review')
  })

  it('filters by due date window', () => {
    const results = applyProjectFilters(MOCK_PROJECTS, {
      fromDate: '2026-03-01',
      toDate: '2026-03-20',
    })

    expect(results.map((project) => project.id)).toEqual(['project-001', 'project-002'])
  })

  it('filters by value range', () => {
    const results = applyProjectFilters(MOCK_PROJECTS, {
      minValue: 800000,
      maxValue: 1300000,
    })

    expect(results.map((project) => project.id)).toEqual(['project-002', 'project-005'])
  })
})

describe('project management kanban grouping', () => {
  it('groups records by every board state including empty columns', () => {
    const grouped = groupProjectsByKanbanState(MOCK_PROJECTS.slice(0, 2))

    expect(grouped.Draft).toHaveLength(1)
    expect(grouped['In Progress']).toHaveLength(1)
    expect(grouped.Review).toHaveLength(0)
    expect(grouped.Submitted).toHaveLength(0)
    expect(grouped.Won).toHaveLength(0)
    expect(grouped.Lost).toHaveLength(0)
  })
})
