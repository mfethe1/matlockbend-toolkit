import { KANBAN_STATES, type KanbanState, type ProjectFilters, type ProjectRecord } from './types'

const toDate = (value: string) => new Date(`${value}T00:00:00.000Z`)

export function applyProjectFilters(projects: ProjectRecord[], filters: ProjectFilters): ProjectRecord[] {
  return projects.filter((project) => {
    if (filters.status && filters.status !== 'All' && project.status !== filters.status) {
      return false
    }

    const dueDate = toDate(project.bidDueDate)

    if (filters.fromDate && dueDate < toDate(filters.fromDate)) {
      return false
    }

    if (filters.toDate && dueDate > toDate(filters.toDate)) {
      return false
    }

    if (typeof filters.minValue === 'number' && project.bidValue < filters.minValue) {
      return false
    }

    if (typeof filters.maxValue === 'number' && project.bidValue > filters.maxValue) {
      return false
    }

    return true
  })
}

export function groupProjectsByKanbanState(projects: ProjectRecord[]): Record<KanbanState, ProjectRecord[]> {
  const grouped = Object.fromEntries(KANBAN_STATES.map((state) => [state, []])) as unknown as Record<
    KanbanState,
    ProjectRecord[]
  >

  for (const project of projects) {
    grouped[project.status].push(project)
  }

  return grouped
}
