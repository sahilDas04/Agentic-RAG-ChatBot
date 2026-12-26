import { useSyncExternalStore } from "react"

const MOBILE_BREAKPOINT = 768

const MOBILE_QUERY =
  `(max-width: ${MOBILE_BREAKPOINT - 1}px)`


// Subscribe to screen size changes
function subscribe(callback: () => void) {

  const mediaQuery = window.matchMedia(MOBILE_QUERY)

  mediaQuery.addEventListener("change", callback)

  return () => {
    mediaQuery.removeEventListener("change", callback)
  }

}


// Get current mobile state
function getSnapshot(): boolean {

  return window.matchMedia(MOBILE_QUERY).matches

}


// Server-side fallback
function getServerSnapshot(): boolean {

  return false

}


// Mobile detection hook
export function useIsMobile(): boolean {

  return useSyncExternalStore(
    subscribe,
    getSnapshot,
    getServerSnapshot
  )

}