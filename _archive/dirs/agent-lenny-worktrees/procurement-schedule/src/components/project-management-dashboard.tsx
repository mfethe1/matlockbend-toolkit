'use client'

import Link from 'next/link'
import { useMemo, useState } from 'react'

import { applyProjectFilters, groupProjectsByKanbanState } from '@/lib/project-management/filters'
import { KANBAN_STATES, type ProjectFilters, type ProjectRecord } from '@/lib/project-management/types'

function formatCurrency(value: number) {
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(
    value,
  )
}

export function ProjectManagementDashboard({ projects }: { projects: ProjectRecord[] }) {
  const [filters, setFilters] = useState<ProjectFilters>({ status: 'All' })

  const filteredProjects = useMemo(() => applyProjectFilters(projects, filters), [projects, filters])
  const columns = useMemo(() => groupProjectsByKanbanState(filteredProjects), [filteredProjects])

  return (
    <div className="space-y-8">
      <section className="rounded-lg border border-gray-200 bg-white p-4">
        <h2 className="text-lg font-semibold text-gray-900">Project Filters</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <label className="text-sm text-gray-700">
            Status
            <select
              className="mt-1 w-full rounded-md border border-gray-300 px-2 py-1"
              value={filters.status ?? 'All'}
              onChange={(event) => setFilters((prev) => ({ ...prev, status: event.target.value as ProjectFilters['status'] }))}
            >
              <option value="All">All</option>
              {KANBAN_STATES.map((state) => (
                <option key={state} value={state}>
                  {state}
                </option>
              ))}
            </select>
          </label>

          <label className="text-sm text-gray-700">
            Due From
            <input
              type="date"
              className="mt-1 w-full rounded-md border border-gray-300 px-2 py-1"
              value={filters.fromDate ?? ''}
              onChange={(event) => setFilters((prev) => ({ ...prev, fromDate: event.target.value || undefined }))}
            />
          </label>

          <label className="text-sm text-gray-700">
            Due To
            <input
              type="date"
              className="mt-1 w-full rounded-md border border-gray-300 px-2 py-1"
              value={filters.toDate ?? ''}
              onChange={(event) => setFilters((prev) => ({ ...prev, toDate: event.target.value || undefined }))}
            />
          </label>

          <label className="text-sm text-gray-700">
            Min Value
            <input
              type="number"
              className="mt-1 w-full rounded-md border border-gray-300 px-2 py-1"
              value={filters.minValue ?? ''}
              onChange={(event) =>
                setFilters((prev) => ({ ...prev, minValue: event.target.value ? Number(event.target.value) : undefined }))
              }
            />
          </label>

          <label className="text-sm text-gray-700">
            Max Value
            <input
              type="number"
              className="mt-1 w-full rounded-md border border-gray-300 px-2 py-1"
              value={filters.maxValue ?? ''}
              onChange={(event) =>
                setFilters((prev) => ({ ...prev, maxValue: event.target.value ? Number(event.target.value) : undefined }))
              }
            />
          </label>
        </div>
      </section>

      <section>
        <h2 className="text-lg font-semibold text-gray-900">Kanban Board</h2>
        <div className="mt-4 grid gap-4 lg:grid-cols-3 xl:grid-cols-6" data-testid="kanban-board">
          {KANBAN_STATES.map((state) => (
            <article key={state} className="min-h-52 rounded-lg border border-gray-200 bg-gray-50 p-3">
              <header className="mb-3 flex items-center justify-between">
                <h3 className="text-sm font-semibold text-gray-900">{state}</h3>
                <span className="rounded bg-white px-2 py-0.5 text-xs text-gray-600">{columns[state].length}</span>
              </header>

              <div className="space-y-2">
                {columns[state].map((project) => (
                  <Link
                    key={project.id}
                    href={`/dashboard/projects/${project.id}`}
                    className="block rounded-md border border-gray-200 bg-white p-2 text-sm hover:border-blue-400"
                  >
                    <p className="font-medium text-gray-900">{project.name}</p>
                    <p className="text-xs text-gray-600">{project.client}</p>
                    <p className="mt-1 text-xs text-gray-700">{formatCurrency(project.bidValue)}</p>
                    <p className="text-xs text-gray-500">Due {project.bidDueDate}</p>
                  </Link>
                ))}
                {columns[state].length === 0 ? <p className="text-xs text-gray-500">No projects</p> : null}
              </div>
            </article>
          ))}
        </div>
      </section>
    </div>
  )
}
