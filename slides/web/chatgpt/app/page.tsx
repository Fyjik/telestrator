'use client'
import {useEffect} from 'react'

export default function Page() {
  useEffect(() => {
    window.location.replace('/pen/index.html' + location.search)
  }, [])
  return <a href="/pen/index.html">Open Telestrator Slides</a>
}
