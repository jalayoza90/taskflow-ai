import { useSelector } from 'react-redux'
import type { RootState } from '../../app/store'
import { sessionStarted, sessionEnded } from './authSlice'

export { sessionStarted, sessionEnded }
export const authSliceActions = { sessionStarted, sessionEnded }

export function useAccessToken(): string | null {
  return useSelector((state: RootState) => state.auth.accessToken)
}
