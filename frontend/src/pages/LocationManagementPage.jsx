import { useEffect, useState } from 'react'
import { Cpu, Edit2, MapPin, Plus, Trash2 } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { useAuth } from '../context/AuthContext'
import LocationMap from '../components/map/LocationMap'
import { LoadingSpinner, Modal, StatusBadge } from '../components/common/UI'

export default function LocationManagementPage() {
  const { isAdmin } = useAuth()
  const [locations, setLocations] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [locModal, setLocModal] = useState(false)
  const [editingLoc, setEditingLoc] = useState(null)
  const [locForm, setLocForm] = useState({
    name: '',
    code: '',
    address: '',
    facility_type: 'Facility',
    latitude: '',
    longitude: '',
    status: 'Active',
    description: '',
  })

  const [assetModal, setAssetModal] = useState(false)
  const [assetForm, setAssetForm] = useState({
    location_id: '',
    name: '',
    asset_tag: '',
    category: 'Equipment',
    model_number: '',
    has_pressure_sensor: true,
  })

  const loadLocations = async () => {
    try {
      const res = await api.get('/locations?include_assets=true')
      setLocations(res.data.locations || [])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadLocations()
  }, [])

  const openCreateLoc = () => {
    setEditingLoc(null)
    setLocForm({
      name: '',
      code: '',
      address: '',
      facility_type: 'Facility',
      latitude: '',
      longitude: '',
      status: 'Active',
      description: '',
    })
    setError('')
    setLocModal(true)
  }

  const openEditLoc = (loc) => {
    setEditingLoc(loc)
    setLocForm({
      name: loc.name,
      code: loc.code,
      address: loc.address,
      facility_type: loc.facility_type,
      latitude: loc.latitude ?? '',
      longitude: loc.longitude ?? '',
      status: loc.status,
      description: loc.description || '',
    })
    setError('')
    setLocModal(true)
  }

  const saveLocation = async (e) => {
    e.preventDefault()
    setError('')
    try {
      if (editingLoc) {
        await api.put(`/locations/${editingLoc.id}`, locForm)
      } else {
        await api.post('/locations', locForm)
      }
      setLocModal(false)
      loadLocations()
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  const deleteLocation = async (loc) => {
    if (!window.confirm(`Delete location "${loc.name}"?`)) return
    setError('')
    try {
      await api.delete(`/locations/${loc.id}`)
      loadLocations()
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  const openAddAsset = (locId) => {
    setAssetForm({
      location_id: locId,
      name: '',
      asset_tag: '',
      category: 'Equipment',
      model_number: '',
      has_pressure_sensor: true,
    })
    setError('')
    setAssetModal(true)
  }

  const saveAsset = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.post('/assets', assetForm)
      setAssetModal(false)
      loadLocations()
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  if (loading) return <LoadingSpinner label="Loading locations and assets..." />

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Location & Asset Management</h1>
          <p className="text-sm text-slate-500">
            Manage monitored facilities, equipment sensors, and geographic status
          </p>
        </div>
        {isAdmin && (
          <button
            type="button"
            onClick={openCreateLoc}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold self-start"
          >
            <Plus className="w-4 h-4" /> Add Location
          </button>
        )}
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">
          {error}
        </div>
      )}

      {/* Interactive Leaflet Map */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-bold text-navy-900 flex items-center gap-2">
            <MapPin className="w-4 h-4 text-blue-600" /> Facility Geographic Map
          </h2>
          <span className="text-xs text-slate-500">
            Markers colored by live monitoring health
          </span>
        </div>
        <LocationMap locations={locations} />
      </div>

      {/* Location Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {locations.map((loc) => (
          <div key={loc.id} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-bold text-blue-700">{loc.code}</span>
                  <StatusBadge label={loc.status} />
                  <StatusBadge label={loc.monitoring_health} />
                </div>
                <h3 className="text-lg font-bold text-navy-900 mt-1">{loc.name}</h3>
                <p className="text-xs text-slate-500">{loc.address}</p>
              </div>
              {isAdmin && (
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => openEditLoc(loc)}
                    className="p-1.5 rounded-lg border border-slate-200 hover:bg-slate-100 text-slate-600"
                    title="Edit location"
                  >
                    <Edit2 className="w-3.5 h-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => deleteLocation(loc)}
                    className="p-1.5 rounded-lg border border-slate-200 hover:bg-red-50 text-red-600"
                    title="Delete location"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              )}
            </div>

            {loc.description && <p className="text-xs text-slate-600">{loc.description}</p>}

            <div className="pt-3 border-t border-slate-100">
              <div className="flex items-center justify-between mb-2">
                <p className="text-xs font-bold uppercase text-slate-500 flex items-center gap-1.5">
                  <Cpu className="w-3.5 h-3.5" /> Monitored Assets ({loc.assets?.length || 0})
                </p>
                {isAdmin && (
                  <button
                    type="button"
                    onClick={() => openAddAsset(loc.id)}
                    className="text-xs font-semibold text-blue-600 hover:underline"
                  >
                    + Add Asset
                  </button>
                )}
              </div>
              <div className="space-y-2">
                {(loc.assets || []).map((a) => (
                  <div
                    key={a.id}
                    className="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 border border-slate-200 text-xs"
                  >
                    <div>
                      <p className="font-semibold text-navy-900">{a.name}</p>
                      <p className="text-[11px] text-slate-500">
                        {a.asset_tag} • {a.category}
                      </p>
                    </div>
                    <StatusBadge label={a.status} />
                  </div>
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Add/Edit Location Modal */}
      <Modal
        open={locModal}
        onClose={() => setLocModal(false)}
        title={editingLoc ? 'Edit Location' : 'Add Monitoring Location'}
      >
        <form onSubmit={saveLocation} className="space-y-3.5">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Name</label>
              <input
                type="text"
                required
                value={locForm.name}
                onChange={(e) => setLocForm({ ...locForm, name: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Code</label>
              <input
                type="text"
                required
                value={locForm.code}
                onChange={(e) => setLocForm({ ...locForm, code: e.target.value })}
                placeholder="LOC-005"
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Address</label>
            <input
              type="text"
              required
              value={locForm.address}
              onChange={(e) => setLocForm({ ...locForm, address: e.target.value })}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Facility Type</label>
              <input
                type="text"
                value={locForm.facility_type}
                onChange={(e) => setLocForm({ ...locForm, facility_type: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Status</label>
              <select
                value={locForm.status}
                onChange={(e) => setLocForm({ ...locForm, status: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              >
                <option value="Active">Active</option>
                <option value="Maintenance">Maintenance</option>
                <option value="Inactive">Inactive</option>
              </select>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Latitude</label>
              <input
                type="number"
                step="any"
                value={locForm.latitude}
                onChange={(e) => setLocForm({ ...locForm, latitude: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Longitude</label>
              <input
                type="number"
                step="any"
                value={locForm.longitude}
                onChange={(e) => setLocForm({ ...locForm, longitude: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Description</label>
            <textarea
              rows={2}
              value={locForm.description}
              onChange={(e) => setLocForm({ ...locForm, description: e.target.value })}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <div className="pt-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setLocModal(false)}
              className="px-4 py-2 rounded-lg border border-slate-300 text-xs font-semibold"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
            >
              Save Location
            </button>
          </div>
        </form>
      </Modal>

      {/* Add Asset Modal */}
      <Modal
        open={assetModal}
        onClose={() => setAssetModal(false)}
        title="Add Equipment / Sensor Asset"
      >
        <form onSubmit={saveAsset} className="space-y-3.5">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Asset Name</label>
              <input
                type="text"
                required
                value={assetForm.name}
                onChange={(e) => setAssetForm({ ...assetForm, name: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Asset Tag</label>
              <input
                type="text"
                required
                value={assetForm.asset_tag}
                onChange={(e) => setAssetForm({ ...assetForm, asset_tag: e.target.value })}
                placeholder="AST-501"
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Category</label>
              <input
                type="text"
                value={assetForm.category}
                onChange={(e) => setAssetForm({ ...assetForm, category: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Model Number</label>
              <input
                type="text"
                value={assetForm.model_number}
                onChange={(e) => setAssetForm({ ...assetForm, model_number: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
          </div>
          <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={assetForm.has_pressure_sensor}
              onChange={(e) =>
                setAssetForm({ ...assetForm, has_pressure_sensor: e.target.checked })
              }
            />
            Equipped with Pressure Sensor
          </label>
          <div className="pt-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setAssetModal(false)}
              className="px-4 py-2 rounded-lg border border-slate-300 text-xs font-semibold"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
            >
              Add Asset
            </button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
