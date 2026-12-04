import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import LoginPage from '../pages/LoginPage'
import InspectionDetailsPage from '../pages/InspectionDetailsPage'
import LiveMonitoringPage from '../pages/LiveMonitoringPage'
import DashboardPage from '../pages/DashboardPage'
import ReportsAnalyticsPage from '../pages/ReportsAnalyticsPage'
import api from '../services/api'

vi.mock('../services/api', () => {
  return {
    default: {
      get: vi.fn(),
      post: vi.fn(),
      put: vi.fn(),
      delete: vi.fn(),
    },
    getErrorMessage: (err, fb = 'Error') => err?.message || fb,
    getProtectedFileUrl: (p) => `/api/uploads/${p}`,
  }
})

const mockLogin = vi.fn()
const mockNavigate = vi.fn()

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockNavigate,
    useParams: () => ({ id: '1' }),
  }
})

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    user: { id: 2, full_name: 'Marcus Cole', role: 'INSPECTOR' },
    role: 'INSPECTOR',
    isAdmin: false,
    isInspector: true,
    isViewer: false,
    canWriteOperations: true,
    login: mockLogin,
    logout: vi.fn(),
  }),
}))

vi.mock('../context/SocketContext', () => ({
  useSocket: () => ({
    connected: true,
    latestReadings: {},
    recentAlerts: [],
    activityEvents: [],
    unreadCount: 0,
    setUnreadCount: vi.fn(),
  }),
}))

describe('Frontend Core Workflows', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('autofills demo credentials and submits login form', async () => {
    mockLogin.mockResolvedValue({ role: 'ADMIN' })
    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    )

    fireEvent.click(screen.getByText('ADMIN'))
    expect(screen.getByPlaceholderText('admin@smartmonitor.io').value).toBe(
      'admin@smartmonitor.io'
    )

    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))
    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith('admin@smartmonitor.io', 'Admin@123')
      expect(mockNavigate).toHaveBeenCalledWith('/dashboard')
    })
  })

  it('requires remark when marking inspection checklist item as Fail', async () => {
    api.get.mockResolvedValueOnce({
      data: {
        inspection: {
          id: 1,
          inspection_code: 'INSP-2026-0001',
          title: 'Weekly Chiller Audit',
          location_name: 'North Cold Storage Plant',
          inspector_id: 2,
          inspector_name: 'Marcus Cole',
          scheduled_date: '2026-12-03',
          priority: 'High',
          status: 'In Progress',
          results: [
            {
              id: 10,
              item_order: 1,
              item_title: 'Verify intake air filter',
              is_required: true,
              result: null,
              remarks: '',
            },
          ],
        },
      },
    })

    render(
      <MemoryRouter>
        <InspectionDetailsPage />
      </MemoryRouter>
    )

    await waitFor(() => screen.getByText(/Verify intake air filter/i))
    fireEvent.click(screen.getByRole('button', { name: 'Fail' }))
    fireEvent.click(screen.getByRole('button', { name: /Complete Inspection/i }))

    expect(
      await screen.findByText(/A remark is required when marking/i)
    ).toBeInTheDocument()
    expect(api.post).not.toHaveBeenCalled()
  })

  it('displays DEMO / SIMULATED DATA banner and sensor cards in Live Monitoring', async () => {
    api.get.mockImplementation((url) => {
      if (url === '/monitoring/live') {
        return Promise.resolve({
          data: {
            simulator_enabled: true,
            points: [
              {
                asset_id: 1,
                asset_name: 'Cryo Chiller Unit A1',
                asset_tag: 'AST-CH-101',
                location_name: 'North Cold Storage Plant',
                temperature: 22.4,
                humidity: 47.0,
                pressure: 101.5,
                operational_status: 'Normal',
                alert_status: 'Clear',
                is_simulated: true,
                recorded_at: '2026-12-03T08:00:00Z',
              },
            ],
          },
        })
      }
      if (url.startsWith('/locations')) {
        return Promise.resolve({ data: { locations: [] } })
      }
      if (url === '/thresholds') {
        return Promise.resolve({ data: { thresholds: [] } })
      }
      return Promise.resolve({ data: { readings: [] } })
    })

    render(
      <MemoryRouter>
        <LiveMonitoringPage />
      </MemoryRouter>
    )

    const matches = await screen.findAllByText(/Cryo Chiller Unit A1/i)
    expect(matches.length).toBeGreaterThan(0)
    expect(screen.getByText(/DEMO \/ SIMULATED DATA:/i)).toBeInTheDocument()
    expect(screen.getByText('22.4°C')).toBeInTheDocument()
  })

  it('renders database-driven KPI stats and recent inspections on Dashboard', async () => {
    api.get.mockResolvedValueOnce({
      data: {
        stats: {
          total_locations: 4,
          active_monitoring_points: 6,
          total_inspections: 5,
          completed_inspections: 2,
          pending_inspections: 3,
          open_issues: 2,
          critical_alerts: 1,
        },
        charts: {
          inspection_completion: [{ name: 'Completed', value: 2 }],
          issue_status: [{ name: 'Open', value: 1 }],
          weekly_performance: [],
          monthly_performance: [],
        },
        recent_inspections: [
          {
            id: 1,
            inspection_code: 'INSP-2026-0001',
            title: 'Weekly Chiller Thermal Audit',
            location_name: 'North Cold Storage Plant',
            inspector_name: 'Marcus Cole',
            scheduled_date: '2026-12-03',
            priority: 'High',
            status: 'Completed',
          },
        ],
        critical_alerts: [],
        activity_feed: [],
      },
    })

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    )

    expect(await screen.findByText('Operations Dashboard')).toBeInTheDocument()
    expect(screen.getByText('INSP-2026-0001')).toBeInTheDocument()
    expect(screen.getByText('Weekly Chiller Thermal Audit')).toBeInTheDocument()
  })

  it('switches report types and renders export controls in Reports & Analytics', async () => {
    api.get.mockImplementation((url) => {
      if (url.startsWith('/locations')) {
        return Promise.resolve({ data: { locations: [] } })
      }
      return Promise.resolve({
        data: {
          report_type: 'daily',
          title: 'Daily Inspection Report',
          columns: ['inspection_code', 'status'],
          rows: [{ inspection_code: 'INSP-2026-0001', status: 'Completed' }],
          chart_data: [],
          summary: { total: 1, completed: 1, overdue: 0 },
        },
      })
    })

    render(
      <MemoryRouter>
        <ReportsAnalyticsPage />
      </MemoryRouter>
    )

    expect(await screen.findByText('Reports & Analytics')).toBeInTheDocument()
    expect(await screen.findByText('INSP-2026-0001')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Export CSV/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Export PDF/i })).toBeInTheDocument()
  })
})
