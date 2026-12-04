import { useEffect, useRef } from 'react'
import L from 'leaflet'

export default function LocationMap({ locations = [] }) {
  const containerRef = useRef(null)
  const mapRef = useRef(null)

  useEffect(() => {
    if (!containerRef.current) return
    if (!mapRef.current) {
      mapRef.current = L.map(containerRef.current).setView([40.8, -81.8], 6)
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors',
      }).addTo(mapRef.current)
    }

    const map = mapRef.current
    const layerGroup = L.layerGroup().addTo(map)
    const coords = []

    locations.forEach((loc) => {
      if (loc.latitude == null || loc.longitude == null) return
      coords.push([loc.latitude, loc.longitude])
      const color =
        loc.monitoring_health === 'Critical'
          ? '#DC2626'
          : loc.monitoring_health === 'Warning'
          ? '#D97706'
          : '#16A34A'

      const marker = L.circleMarker([loc.latitude, loc.longitude], {
        radius: 10,
        fillColor: color,
        color: '#0F172A',
        weight: 2,
        opacity: 1,
        fillOpacity: 0.85,
      })

      marker.bindPopup(
        `<div style="font-family:sans-serif;font-size:12px;">
          <strong>${loc.name}</strong><br/>
          Code: ${loc.code}<br/>
          Status: ${loc.status} (${loc.monitoring_health})<br/>
          Assets: ${loc.asset_count}
        </div>`
      )
      marker.addTo(layerGroup)
    })

    if (coords.length > 0) {
      map.fitBounds(coords, { padding: [40, 40], maxZoom: 11 })
    }

    return () => {
      layerGroup.remove()
    }
  }, [locations])

  useEffect(() => {
    return () => {
      if (mapRef.current) {
        mapRef.current.remove()
        mapRef.current = null
      }
    }
  }, [])

  return (
    <div
      ref={containerRef}
      className="w-full h-72 rounded-xl border border-slate-200 bg-slate-100"
    />
  )
}
