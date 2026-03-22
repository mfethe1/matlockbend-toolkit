export const KANBAN_STATES = [
  'Draft',
  'In Progress',
  'Review',
  'Submitted',
  'Won',
  'Lost',
] as const

export type KanbanState = (typeof KANBAN_STATES)[number]

export type ProjectRecord = {
  id: string
  name: string
  client: string
  status: KanbanState
  bidValue: number
  bidDueDate: string
  updatedAt: string
}

export type ProjectFilters = {
  status?: KanbanState | 'All'
  fromDate?: string
  toDate?: string
  minValue?: number
  maxValue?: number
}

export type ProjectDataSource = 'mock' | 'supabase'

export interface ProjectRepository {
  listProjects(): Promise<ProjectRecord[]>
  getProjectById(projectId: string): Promise<ProjectRecord | null>
}
