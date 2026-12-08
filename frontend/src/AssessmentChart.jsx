import React, { useSyncExternalStore } from 'react'
import 'chart.js/auto'
import { Line } from 'react-chartjs-2'

const systemTheme = window.matchMedia('(prefers-color-scheme: dark)')

function subscribe(listener) {
  systemTheme.addEventListener('change', listener)
  return () => systemTheme.removeEventListener('change', listener)
}

function prefersDark() {
  return systemTheme.matches
}

export default function AssessmentChart({ series }) {
  const dark = useSyncExternalStore(subscribe, prefersDark)
  const accent = dark ? '#58cabc' : '#168c86'
  const text = dark ? '#abbad0' : '#606e81'
  const grid = dark ? '#2e4059' : '#e1e6ed'
  const points = {
    labels: series.map((item, index) => 'Attempt ' + (index + 1) + ' · ' + new Date(item.evaluated).toLocaleDateString()),
    datasets: [{
      label: 'Assessment score (%)',
      data: series.map(item => item.score),
      borderColor: accent,
      backgroundColor: accent,
    }],
  }
  return <Line aria-label="Assessment score over time" role="img" data={points}
    options={{
      animation: false,
      color: text,
      scales: {
        x: { ticks: { color: text }, grid: { color: grid } },
        y: { min: 0, max: 100, ticks: { color: text }, grid: { color: grid } },
      },
    }} />
}
