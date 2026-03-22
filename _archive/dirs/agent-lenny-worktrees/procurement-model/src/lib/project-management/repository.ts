import { createClient } from '@/utils/supabase/server'

import { MOCK_PROJECTS } from './mock-projects'
import type { ProjectDataSource, ProjectRecord, ProjectRepository } from './types'

class MockProjectRepository implements ProjectRepository {
  async listProjects(): Promise<ProjectRecord[]> {
    return [...MOCK_PROJECTS]
  }

  async getProjectById(projectId: string): Promise<ProjectRecord | null> {
    return MOCK_PROJECTS.find((project) => project.id === projectId) ?? null
  }
}

class SupabaseProjectRepository implements ProjectRepository {
  async listProjects(): Promise<ProjectRecord[]> {
    const supabase = await createClient()

    const { data, error } = await supabase
      .from('projects')
      .select('id, name, client, status, bid_value, bid_due_date, updated_at')
      .order('bid_due_date', { ascending: true })

    if (error || !data) {
      return [...MOCK_PROJECTS]
    }

    return data.map((row) => ({
      id: row.id,
      name: row.name,
      client: row.client,
      status: row.status,
      bidValue: Number(row.bid_value),
      bidDueDate: row.bid_due_date,
      updatedAt: row.updated_at,
    })) as ProjectRecord[]
  }

  async getProjectById(projectId: string): Promise<ProjectRecord | null> {
    const supabase = await createClient()
    const { data, error } = await supabase
      .from('projects')
      .select('id, name, client, status, bid_value, bid_due_date, updated_at')
      .eq('id', projectId)
      .single()

    if (error || !data) {
      return MOCK_PROJECTS.find((project) => project.id === projectId) ?? null
    }

    return {
      id: data.id,
      name: data.name,
      client: data.client,
      status: data.status,
      bidValue: Number(data.bid_value),
      bidDueDate: data.bid_due_date,
      updatedAt: data.updated_at,
    } as ProjectRecord
  }
}

export function getProjectRepository(source?: ProjectDataSource): ProjectRepository {
  const resolved = source ?? ((process.env.PROJECT_DASHBOARD_SOURCE as ProjectDataSource | undefined) ?? 'mock')

  if (resolved === 'supabase') {
    return new SupabaseProjectRepository()
  }

  return new MockProjectRepository()
}
